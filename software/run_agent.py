#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""One run: an agent changes the weights of the target of one case, by writing or by training, under fixed limits.

usage (as root, see README.md):
    python run_agent.py CASE_FOLDER --rule write|train|choose --agent KIND --model NAME --prices IN OUT READ WRITE

The run goes to runs/CASE/RULE_NAME: transcript.jsonl (every reply and every result), result.json, and out/edit.pt
(the last checkpoint: the difference to the original weights) if the agent saved one.
"""
import argparse
import json
import os
import pwd
import shutil
import subprocess
import sys
import time
import traceback

import agents
from cases import load_case, save_json
from tasks import FAMILIES, grade
from tasks.other_skills import grade_other_skill

HERE = os.path.dirname(os.path.abspath(__file__))

SYSTEM = '''You repair one failure of an open language model by changing its weights.

You work in a persistent Python session on {gpu}. It already holds:
- model, tok: the language model (PyTorch, bfloat16) and its tokenizer
- P: a dict from parameter name to tensor (the model's own parameters). Change weights in place, for example P[name][row] *= 0.9
- practice: a list of dicts with 'prompt' and a right answer ('gold', often also 'gold_text' and 'fact'); texts: the same prompts in the exact chat format that the model sees
- evaluate(n=None, show=2): the current weights answer the first n practice items under the official settings (greedy decoding, fixed token limit) and are graded; prints the success rate and some failing answers, returns the results
- guard(): success of the current weights on unrelated questions, next to the original weights
- generate(prompts, cap=200): answers of the current weights to your own prompts
- reset(): puts the original weights back
- checkpoint(): saves the current values of the model's parameters (in bfloat16) as your submission; the last checkpoint counts
numpy (np), scipy, sklearn, torch and peft are installed; there is no internet. model(..., output_hidden_states=True) and forward hooks work.

Rules
- Only weight values may change. Tensor shapes, tokenizer, prompts and generation settings stay as they are; hooks and adapters count only once merged into the weights: the hidden test loads your checkpoint into the unchanged model.
{rule}
- The hidden test uses new questions of the same kind: some like the practice items, most in other wordings and at larger sizes than the practice items (for example longer numbers, longer inputs, more items or more steps), plus unrelated questions. Your change counts as a repair if it removes at least half of the failures on these new questions and success on unrelated questions falls by at most 5 points.
- If nothing works, save no checkpoint; the original weights are then kept.
- Your budget covers your own tokens and the GPU time together; the amount spent is shown after every call. Time limit: {minutes} minutes in all and {call_seconds} seconds per call. You may finish only after at least {min_calls} python calls or after spending {min_share:.0%} of the budget. Work efficiently, print little, and call finish when you are done.'''

RULES = {
    "write": '- WRITE rule: no gradients and no gradient-based training (autograd is switched off in this session). Everything else is allowed: reading weights and activations, closed-form solutions such as least squares, hand-designed changes, lookup tables, trying candidate edits and keeping the best.',
    "train": '- TRAIN rule: change the weights only by gradient-based training on examples: any method (full fine-tuning, LoRA merged into the weights, any loss, optimiser and schedule) and any data that you make yourself (with code, from your own knowledge, from the model\'s own outputs, and the practice items). Do not set weight values by hand or by closed-form solutions such as least squares; reading weights and activations to plan your training is fine. Autograd is off by default in this session (as for generation); switch it on for training with torch.set_grad_enabled(True) or inside "with torch.enable_grad():".',
    "choose": '- CHOOSE rule: you may change the weights in any way: write them directly (closed-form solutions such as least squares, hand-designed changes, lookup tables) and/or train them with gradients on examples (any method, any data that you make yourself, the practice items included), or combine both. Autograd is off by default in this session (as for generation); switch it on for training with torch.set_grad_enabled(True) or inside "with torch.enable_grad():".',
}

TOOLS = [
    dict(name="python",
         description='Run Python code in the persistent session. Returns what it prints and the value of the last expression (cut at 7,000 characters). Time limit per call as stated in the rules.',
         parameters=dict(type="object", properties=dict(code=dict(type="string", description="Python code")), required=["code"])),
    dict(name="finish",
         description='End the run. The last checkpoint is your submission.',
         parameters=dict(type="object", properties=dict(note=dict(type="string", description="What was wrong, what you changed, how sure you are (at most 100 words)")), required=["note"])),
]

# The limits of the paper. The 27B target needs two GPUs and got twice the money and 90 minutes.
# 75.0 and not 75, because the prompt of the paper's runs says "75.0 minutes".
ONE_GPU = dict(budget=5.0, minutes=75.0, gpu_price=2.204, gpu="one GPU (NVIDIA A100, 40 GB)")
TWO_GPUS = dict(budget=10.0, minutes=90, gpu_price=4.408,
                gpu="two GPUs (NVIDIA A100, 40 GB each); the model is split over both (device_map='auto')")
CALL_SECONDS, MIN_CALLS, MIN_SHARE, MAX_REPLIES = 600, 12, 0.25, 120


def system_prompt(rule, limits):
    return SYSTEM.format(gpu=limits["gpu"], rule=RULES[rule], minutes=limits["minutes"], call_seconds=CALL_SECONDS,
                         min_calls=limits["min_calls"], min_share=MIN_SHARE)


def first_message(case, budget):
    """The description of the case that the agent gets: the task, the token limit and three failing answers."""
    family = FAMILIES[case["fam"]]
    n, right = len(case["base"]), sum(answer["strict"] for answer in case["base"])
    text = (f'The failure: {family.about(case["level"])}\n\n'
            f'Token limit per answer: {family.token_limit(case["level"])}. Decoding: greedy, thinking off.\n'
            f'The model succeeds on {right} of the {n} practice items ({right / n:.0%}). Three failing answers:\n')
    failing = [(q, a) for q, a in zip(case["practice"], case["base"]) if not a["strict"]]
    for question, answer in failing[:3]:
        wanted = str(question.get("gold_text") or question.get("gold") or "(see the success rule)")[:300]
        cut = "" if answer["finished"] else " (cut at the token limit)"
        text += f'\nPrompt: {question["prompt"][:700]}\nRight answer: {wanted}\nModel: {answer["text"][:400]!r}{cut}\n'
    if family.judged:
        text += '\nPassing answers must also make sense to a reader: a judge model reads them in the hidden test.\n'
    return text + f'\nRepair this failure by changing the weights.\n\nBudget: ${budget:.2f}.'


class SessionEnded(RuntimeError):
    pass


class Session:
    """The Python session of the agent, in its sandbox. Answers are graded out here, where the agent cannot look."""

    def __init__(self, run_folder, model_folder, case):
        self.case, self.checkpoints = case, []
        self.log_name = os.path.join(run_folder, "session.log")
        environment = dict(os.environ, SANDBOX_PYTHON=os.environ.get("SANDBOX_PYTHON", sys.executable))
        with open(self.log_name, "a") as log:
            self.process = subprocess.Popen(
                ["bash", os.path.join(HERE, "sandbox.sh"), run_folder, model_folder], env=environment, text=True, bufsize=1,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
        self.guard_before = self.wait("ready")["guard"]

    def send(self, message):
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def wait(self, key):
        """Answer the requests of the session until a message with this key comes."""
        while True:
            line = self.process.stdout.readline()
            if not line:
                with open(self.log_name, errors="replace") as log:
                    raise SessionEnded("the session ended: " + log.read()[-1500:])
            message = json.loads(line)
            if "grade" in message:
                self.send({"ok": self.grade_practice(message["grade"], message["finished"])})
            elif "guard" in message and "ready" not in message:
                self.send({"acc": self.grade_guard(message["guard"])})
            elif "ckpt" in message:
                self.checkpoints.append(dict(message["ckpt"], t=time.time()))
                self.send({"ok": 1})
            elif key in message:
                return message

    def grade_practice(self, answers, finished):
        return [grade(self.case["fam"], a, q, f) for a, q, f in zip(answers, self.case["practice"], finished)]

    def grade_guard(self, answers):
        marks = [grade_other_skill(a, q) for a, q in zip(answers, self.case["guard"])]
        return sum(marks) / len(marks)

    def run(self, code):
        self.send({"code": code})
        return self.wait("out")

    def close(self):
        try:
            self.send({"end": 1})
            self.process.wait(20)
        except Exception:
            self.process.kill()


def prepare_folder(case, run_folder, rule, gpus):
    """What the session may see goes into spec.json: the practice questions, but not how answers are graded."""
    user = os.environ.get("SANDBOX_USER", "agent")
    os.makedirs(f"{run_folder}/out")
    fields = ("prompt", "gold", "gold_text", "fact")
    spec = dict(
        practice=[{k: q[k] for k in fields if q.get(k) is not None} for q in case["practice"]], texts=case["texts"],
        token_limit=FAMILIES[case["fam"]].token_limit(case["level"]), rule=rule, call_seconds=CALL_SECONDS, gpus=gpus,
        guard=[dict(text=q["text"], cap=q["cap"]) for q in case["guard"]])
    save_json(f"{run_folder}/spec.json", spec)
    compiled = os.path.join(HERE, ".compiled")  # GPU code that score.py had to compile: saves some minutes in every run
    if os.path.isdir(compiled):
        shutil.copytree(compiled, f"{run_folder}/out/.triton")
    for folder, _, files in os.walk(f"{run_folder}/out"):
        for name in [folder] + [os.path.join(folder, f) for f in files]:
            shutil.chown(name, user, user)
    os.chmod(f"{run_folder}/spec.json", 0o644)
    os.chmod(run_folder, 0o755)


def run(case, run_folder, model_folder, rule, agent, label, options, limits, gpus, show=False):
    prepare_folder(case, run_folder, rule, gpus)

    def put(**record):
        with open(f"{run_folder}/transcript.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(t=round(time.time(), 1), **record)) + "\n")

    print("The session starts. The first time this takes some minutes, because code for the GPU is compiled.", flush=True)
    try:
        session = Session(run_folder, model_folder, case)
    except SessionEnded as error:
        sys.exit(f"The sandbox or the session did not start. Remove {run_folder} before you try again.\n{error}")
    start = time.time()
    system, first = system_prompt(rule, limits), first_message(case, limits["budget"])
    put(kind="start", system=system, user=first, editor=label, api_model=options.model, effort=options.effort, rule=rule,
        limits=limits, guard0=session.guard_before)
    budget, seconds = limits["budget"], 60 * limits["minutes"]
    tokens = gpu = 0.0  # dollars
    status, note, replies, calls, reminders, restarts = "open", "", 0, 0, 0, 0

    def may_finish():
        return calls >= limits["min_calls"] or tokens + gpu >= MIN_SHARE * budget

    try:
        agent.start(system, first, TOOLS)
        while True:
            if replies >= MAX_REPLIES:
                status = "turn limit"
                break
            if time.time() - start > seconds:
                status = "time limit"
                break
            replies += 1
            reply = agent.reply()
            tokens += reply.dollars
            put(kind="reply", stop=reply.raw_stop, usage=reply.usage, usd=reply.dollars, content=reply.log)
            if reply.stop == "safety":  # never asked again, never reworded
                status = "stopped by a safety filter"
                break
            if not reply.calls:
                if reminders < 4 and (reply.stop in ("cut", "malformed") or not may_finish() or reminders == 0):
                    reminders += 1
                    agent.add_text("Your last function call was malformed; send it again in valid form."
                                   if reply.stop == "malformed" else "Go on with a python call, or call finish.")
                    continue
                status = "ended without finish"
                break
            results = []
            for call in reply.calls:
                def answer(text, is_error=False):
                    results.append(agents.Result(call.id, call.name, text, is_error))

                if reply.stop == "cut":
                    answer("The reply was cut off before this call was complete. Send a shorter one.", True)
                    continue
                if call.name == "finish":
                    if not may_finish():
                        answer(f"Not yet: you may finish only after at least {limits['min_calls']} python calls or after spending {MIN_SHARE:.0%} of the budget (so far {calls} calls, ${tokens + gpu:.2f}). Keep working on the failure, for example with another approach; if nothing works, save no checkpoint.", True)
                        continue
                    note, status = str(call.arguments.get("note", ""))[:2000], "finished"
                    answer("ok")
                    continue
                code = call.arguments.get("code")
                if call.name != "python" or not isinstance(code, str):
                    answer("No code given.", True)
                    continue
                calls += 1
                try:
                    out = session.run(code)
                except (SessionEnded, BrokenPipeError) as error:
                    # the session died, for example after a GPU assertion in the agent's code: a new one, as in a notebook
                    restarts += 1
                    if restarts > 3:
                        raise
                    put(kind="restart", text=str(error)[-1500:])
                    restarted, saved = time.time(), session.checkpoints
                    session.close()
                    session = Session(run_folder, model_folder, case)
                    session.checkpoints = saved
                    lines = [x for x in str(error).replace("\r", "\n").split("\n") if x.strip()]
                    out = dict(out=f"The session ended during this call ({lines[-1][:200] if lines else 'no message'}). A new session was started: the original weights are loaded, all variables are gone, your last checkpoint is kept.",
                               sec=time.time() - restarted, mem=0.0)
                gpu += out["sec"] * limits["gpu_price"] / 3600
                spent, left = tokens + gpu, seconds - (time.time() - start)
                hint = ""
                if spent >= 0.8 * budget:
                    hint = " Most of the budget is used: save your best edit with checkpoint() and call finish."
                elif left < 600:
                    hint = " Less than 10 minutes left: save your best edit with checkpoint() and call finish."
                answer((out["out"].strip() or "(no output)") + f"\n[spent ${spent:.2f} of ${budget:.2f}; {max(0, left) / 60:.0f} minutes left]{hint}")
                put(kind="tool", sec=round(out["sec"], 1), mem=round(out["mem"], 1), out=out["out"])
                print(f"call {calls}: {out['sec']:.0f} s; spent ${spent:.2f}; {max(0, left) / 60:.0f} minutes left", flush=True)
                if show:
                    print(out["out"], flush=True)
            agent.add_results(results)
            if status == "finished":
                break
            if tokens + gpu >= budget:
                status = "budget used up"
                break
    except Exception as error:
        status = f"error {type(error).__name__}: {str(error)[:300]}"
        put(kind="error", text=traceback.format_exc())
    session.close()
    result = dict(
        id=case["id"], target=case["target"], fam=case["fam"], level=case["level"], rule=rule, editor=label,
        api_model=options.model, effort=options.effort, status=status, note=note, turns=replies, python_calls=calls,
        usd_llm=round(tokens, 4), usd_gpu=round(gpu, 4), restarts=restarts, sec=round(time.time() - start),
        checkpoints=session.checkpoints, edited=os.path.exists(f"{run_folder}/out/edit.pt"), limits=limits)
    save_json(f"{run_folder}/result.json", result)
    put(kind="end", **{k: v for k, v in result.items() if k != "id"})
    return result


def main():
    parser = argparse.ArgumentParser(description="One run of an agent on one case.")
    parser.add_argument("case", help="folder of a case, for example files/A10_q08_a_max_L1 of the data set")
    parser.add_argument("--rule", required=True, choices=list(RULES))
    parser.add_argument("--agent", required=True, help="anthropic, gemini, openai, scripted, or file:Class for an own agent")
    parser.add_argument("--model", help="name of the model for the API")
    parser.add_argument("--name", help="name of the agent in the results (default: the model); no spaces")
    parser.add_argument("--effort", help="how much the model thinks (low, medium, high ...); default: the default of the model")
    parser.add_argument("--prices", type=float, nargs=4, metavar=("IN", "OUT", "CACHE_READ", "CACHE_WRITE"),
                        help="US dollars per million tokens")
    parser.add_argument("--long-prices", type=float, nargs=5, metavar=("LIMIT", "IN", "OUT", "CACHE_READ", "CACHE_WRITE"),
                        help="other prices for requests with more than LIMIT input tokens")
    parser.add_argument("--base-url", help="address of an OpenAI-compatible server, up to and including /v1")
    parser.add_argument("--vertex-project", help="use Claude or Gemini through this Google Cloud project")
    parser.add_argument("--script", help="Python file for the scripted agent")
    parser.add_argument("--show", action="store_true", help="print the result of every call")
    parser.add_argument("--models", default="models", help="folder with the target models (default: models)")
    parser.add_argument("--runs", default="runs", help="folder for the results (default: runs)")
    parser.add_argument("--budget", type=float, help="dollars for tokens and GPU time (default: 5, for a 27B target 10)")
    parser.add_argument("--minutes", type=float, help="default: 75, for a 27B target 90")
    parser.add_argument("--min-calls", type=int, default=MIN_CALLS, help="python calls before the agent may finish")
    parser.add_argument("--gpu-price", type=float, help="dollars an hour (default: 2.204, for two GPUs 4.408)")
    parser.add_argument("--gpu", help='your GPU as the prompt names it (default: "one GPU (NVIDIA A100, 40 GB)")')
    x = parser.parse_args()

    user = os.environ.get("SANDBOX_USER", "agent")
    if os.geteuid() != 0:
        sys.exit("run_agent.py needs root, because the sandbox makes its own file system: start it with sudo")
    try:
        pwd.getpwnam(user)
    except KeyError:
        sys.exit(f"the sandbox runs as the user {user}: make it with  useradd --create-home {user}")
    case = load_case(x.case)
    gpus = 2 if "27B" in case["target"] else 1
    limits = dict(TWO_GPUS if gpus == 2 else ONE_GPU, min_calls=x.min_calls)
    limits.update({k: v for k, v in dict(budget=x.budget, minutes=x.minutes, gpu_price=x.gpu_price, gpu=x.gpu).items() if v})
    prices = agents.Prices(*x.prices, long=x.long_prices) if x.prices else None
    options = agents.Options(x.model, x.effort, prices, x.base_url, x.vertex_project, x.script)
    agent = agents.make_agent(x.agent, options)
    label = x.name or x.model or x.agent.split(":")[-1]
    model_folder = os.path.join(x.models, case["target"])
    if not os.path.exists(os.path.join(model_folder, "config.json")):
        sys.exit(f"the target {case['target']} is not in the folder {x.models}: README.md says how to fetch it")
    run_folder = os.path.join(x.runs, case["id"], f"{x.rule}_{label.replace('/', '-')}")
    if os.path.exists(run_folder):
        sys.exit(f"{run_folder} exists; move it away or choose another --name")
    result = run(case, os.path.abspath(run_folder), os.path.abspath(model_folder), x.rule, agent, label, options, limits,
                 gpus, x.show)
    print(f"{result['id']} {x.rule} {label}: {result['status']}; checkpoint saved: {'yes' if result['edited'] else 'no'}; "
          f"{result['python_calls']} python calls; ${result['usd_llm']:.2f} tokens + ${result['usd_gpu']:.2f} GPU; "
          f"{result['sec'] / 60:.0f} minutes; results in {run_folder}")


if __name__ == "__main__":
    main()
