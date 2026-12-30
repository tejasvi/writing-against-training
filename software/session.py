# SPDX-License-Identifier: Apache-2.0
"""The agent's Python session. sandbox.sh starts it as a user without rights and without network.

It reads one JSON object per line from standard input ({"code": ...}) and writes one per line to standard output:
{"out": ...} for the result of a call, {"grade": ...} and {"guard": ...} to have answers graded outside the sandbox
(the graders are not visible in here), {"ckpt": ...} when a checkpoint was saved.
"""
import ast
import contextlib
import io
import json
import os
import signal
import sys
import time
import traceback

RUN = sys.argv[1]
to_harness = os.fdopen(os.dup(1), "w", buffering=1)
os.dup2(2, 1)  # whatever libraries print goes to the log, not into the JSON lines
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import torch  # noqa: E402

import core  # noqa: E402


def send(message):
    to_harness.write(json.dumps(message) + "\n")
    to_harness.flush()


def receive():
    return json.loads(sys.stdin.readline())


spec = json.load(open(f"{RUN}/spec.json"))
CALL_SECONDS = int(spec["call_seconds"])
target = core.Target(f"{RUN}/model", spec["gpus"])
original = core.copy_of_weights(target.parameters)
NAMES = set(target.parameters)
model, tok, P = target.model, target.tokenizer, target.parameters
practice, texts, guard_questions = spec["practice"], spec["texts"], spec["guard"]

if spec["rule"] == "write":
    def forbidden(*args, **kwargs):
        raise PermissionError("Gradients are not allowed under the WRITE rule.")

    set_grad_enabled = torch.set_grad_enabled

    def only_off(mode):
        if mode:
            forbidden()
        return set_grad_enabled(False)

    torch.Tensor.backward = torch.autograd.backward = torch.autograd.grad = torch.enable_grad = forbidden
    torch.set_grad_enabled = only_off
    for function in ("grad", "vjp", "jvp", "jacrev", "jacfwd", "grad_and_value", "hessian"):
        setattr(torch.func, function, forbidden)


# ---------------------------------------------------------------- what the agent can call
def evaluate(n=None, show=2):
    'Answer the first n practice items (all by default) with the current weights, official settings; prints the success rate and `show` failing answers; returns the results.'
    n = min(n or len(practice), len(practice))
    with torch.no_grad():
        results = target.answers(texts[:n], spec["token_limit"])
    send({"grade": [r["text"] for r in results], "finished": [r["finished"] for r in results]})
    marks = receive()["ok"]
    for result, mark in zip(results, marks):
        result["ok"] = mark
    print(f'success {sum(marks)}/{n} = {sum(marks) / n:.1%}; ended before the token limit: {sum(r["finished"] for r in results)}/{n}')
    for i in [i for i in range(n) if not marks[i]][:show]:
        wanted = str(practice[i].get("gold_text") or practice[i].get("gold"))[:200]
        print(f'--- failing item {i}: wanted {wanted!r}\n    got {results[i]["text"][:500]!r}')
    return results


def answer_guard_questions():
    answers = [None] * len(guard_questions)
    with torch.no_grad():
        for limit in sorted({q["cap"] for q in guard_questions}):
            chosen = [i for i, q in enumerate(guard_questions) if q["cap"] == limit]
            for i, result in zip(chosen, target.answers([guard_questions[i]["text"] for i in chosen], limit)):
                answers[i] = result["text"]
    send({"guard": answers})
    return receive()["acc"]


def guard():
    'Success of the current weights on unrelated questions, next to the original weights.'
    now = answer_guard_questions()
    print(f"unrelated questions: {now:.1%} now, {guard_before:.1%} with the original weights")
    return now


def generate(prompts, cap=200, think=False):
    'Greedy answers of the current weights to your own prompts (the chat format is added).'
    prompts = [prompts] if isinstance(prompts, str) else prompts
    with torch.no_grad():
        return [r["text"] for r in target.answers([target.chat_format(p, think) for p in prompts], cap)]


def reset():
    'Put the original weights back.'
    with torch.no_grad():
        for name, tensor in original.items():
            P[name].data.copy_(tensor.to(P[name].device, P[name].dtype))


def checkpoint():
    'Save the current values of the model parameters (in bfloat16) as your submission. The last checkpoint counts.'
    now = dict(target.model.named_parameters())
    if set(now) != NAMES or any("lora_" in name for name, _ in target.model.named_modules()):
        print('NOT saved: the model has extra modules or renamed parameters (an adapter?). Merge them into the original weights first (for peft: model = model.merge_and_unload()), so that only weight values differ.')
        return
    with torch.no_grad():
        change = core.difference(now, original)
    torch.save(change, f"{RUN}/out/edit.pt.tmp")
    os.replace(f"{RUN}/out/edit.pt.tmp", f"{RUN}/out/edit.pt")
    size = core.size_of_change(change, original)
    print(f'saved: {size["changed"]} values changed in {size["tensors"]} tensors ({size["share"]:.4%} of the weights)')
    send({"ckpt": size})
    receive()


# ---------------------------------------------------------------- the calls
class TimeIsUp(Exception):
    pass


def time_is_up(*args):
    raise TimeIsUp(f"time limit of this call reached ({CALL_SECONDS} s)")


def is_result_list(value):
    return isinstance(value, list) and value and isinstance(value[0], dict) and "ok" in value[0]


def run_code(code, names):
    """Run one call like a notebook cell: print what it prints and the value of its last expression."""
    tree = ast.parse(code)
    last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    exec(compile(tree, "<cell>", "exec"), names)
    if last is not None:
        value = eval(compile(ast.Expression(last.value), "<cell>", "eval"), names)
        if value is not None and not is_result_list(value):
            print(repr(value)[:4000])


guard_before = answer_guard_questions()
names = dict(
    torch=torch, model=model, tok=tok, P=P, practice=practice, texts=texts, evaluate=evaluate, guard=guard,
    generate=generate, reset=reset, checkpoint=checkpoint, __name__="__session__")
exec("import numpy as np, math, json, re, scipy, sklearn", names)
signal.signal(signal.SIGALRM, time_is_up)
send({"ready": True, "guard": guard_before})

while True:
    message = receive()
    if "code" not in message:
        break
    printed, start = io.StringIO(), time.time()
    signal.alarm(CALL_SECONDS)
    try:
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            run_code(message["code"], names)
    except TimeIsUp as error:
        printed.write(f"\n{error}")
    except BaseException:
        printed.write("\n" + traceback.format_exc(limit=-3))
    finally:
        signal.alarm(0)
    text = printed.getvalue()
    if len(text) > 7000:
        text = text[:4500] + f"\n... ({len(text) - 7000} characters left out) ...\n" + text[-2500:]
    send({"out": text, "sec": time.time() - start, "mem": torch.cuda.max_memory_allocated() / 2 ** 30})
