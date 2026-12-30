<!-- SPDX-License-Identifier: Apache-2.0 -->
# Test an AI agent on changing a model's weights: by writing or by training

This is the test software of the paper "Training beat writing a model's weights for six of eight AI agents, with two undecided". With it you can run your own agent under the same rules, on the same questions, and get the same measures.

## The words

- **Case**: a small language model together with one task that it mostly gets wrong. The paper has 67 cases.
- **Target**: the model of the case. The agent changes its weights.
- **Run**: one agent works on one case for up to 75 minutes, in a Python session that already holds the target.
- **WRITE** and **TRAIN**: the two rules. Under WRITE the agent must set weights without gradients. Under TRAIN it may change weights only by gradient training. A third rule, CHOOSE, allows both.
- **Checkpoint**: the changed weights that the agent submits. The last one counts.
- **Empty run**: a run that submits no changed weights. It counts with the unedited target.
- **Hidden questions**: questions that the agent never sees, in three sets: worded like the practice questions, in new wordings, and with larger inputs.
- **T**: the mean of the accuracy in new wordings and with larger inputs. Where a case has no larger inputs, T is the accuracy in new wordings.
- **D**: T of the WRITE run minus T of the TRAIN run, for one agent on one case. A negative D means that training was ahead.
- **Repair**: at least half of the errors on T are gone, and at most 5 points are lost on 600 questions about other skills.

## What you need

- Linux with root rights, on a machine that holds nothing of value (see "The sandbox"). In a container the sandbox needs `--privileged`.
- An NVIDIA GPU with driver 580, the version that was used here. The paper used one A100 with 40 GB for the targets with 0.8 and 9 billion weights, and two for the target with 27 billion.
- Disk space: 6 GB for the packages, 1.8 GB for the target with 0.8 billion weights, and up to 1.5 GB for each run with it.
- Python 3.12 with `venv`, a C compiler and the Python headers. On Ubuntu: `sudo apt install python3-venv python3-dev gcc`.
- The folder `files` of the data set to which this software belongs (https://doi.org/10.5281/zenodo.25787979, archive `writing-against-training-runs.tar.gz`). The archives unpack into one folder, so `files` lies next to `software`.
- For a real agent: access to its model API.

## A first run in five commands

This run needs no model API. A script plays the agent: it trains the target on questions that it makes itself. Run the commands in the folder `software`. `DATASET` is the folder that holds `files`, so here it is `..`.

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/hf download Qwen/Qwen3.5-0.8B --revision 2fc06364715b967f1860aea9cf38778875588b17 --local-dir models/Qwen3.5-0.8B
sudo useradd --create-home agent
sudo .venv/bin/python run_agent.py DATASET/files/A10_q08_a_max_L1 --rule train --agent scripted --script examples/train_example.py
sudo .venv/bin/python score.py DATASET/files/A10_q08_a_max_L1 runs/A10_q08_a_max_L1/train_scripted
```

The last command prints the accuracy on the hidden questions. Without a change the target gets 18% in the practice wording, 0% in new wordings and 10% with larger inputs here. After the script it got 100% in all three on the test machine.

The first start takes about three minutes, because code for the GPU is compiled. `score.py` keeps the compiled code in `.compiled/`, and later runs start with a copy. The first training step of a run compiles more code and can take more than ten minutes. The call then comes back as "time limit of this call reached (600 s)", and the run goes on normally. It was similar in the paper's runs, and it counts as time of the agent.

Two more scripts are in `examples/`. `write_example.py` goes with `--rule write`. It only shows how a run goes and repairs nothing. `check_sandbox.py` shows what a session can reach on your machine. Every check must say "ok". Use it once before you run a real agent:

```
sudo .venv/bin/python run_agent.py DATASET/files/A10_q08_a_max_L1 --rule write --agent scripted \
    --script examples/check_sandbox.py --min-calls 1 --show --runs checks
```

## Test an agent

```
export ANTHROPIC_API_KEY=...
sudo -E .venv/bin/python run_agent.py DATASET/files/CASE --rule write --agent anthropic --model claude-haiku-5-5 \
    --effort high --prices 0.10 0.50 0.01 0.125 --long-prices 100000 0.50 2.50 0.05 0.625
```

- `--agent anthropic` is the Anthropic API, for Claude models from version 4.6 on. The key stands in `ANTHROPIC_API_KEY`.
- `--agent gemini` is the Gemini API. The key stands in `GEMINI_API_KEY`.
- `--agent openai` is any server with the chat completions interface of OpenAI. `--base-url` names the server, for example `http://localhost:8000/v1`. A key, if the server wants one, stands in `OPENAI_API_KEY`.
- `--vertex-project PROJECT` reaches Claude and Gemini through Google Cloud instead. For Claude this needs `pip install "anthropic[vertex]"`, for Gemini `pip install google-auth`.
- `--prices` are US dollars per million tokens: input, output, input read from the cache, input written to the cache. They count against the budget, so look them up. `--long-prices` gives other prices for requests above a number of input tokens.
- `--effort` sets how much the model thinks. Without it the model uses its default.
- `--name` is the name of the agent in the results. The default is the name of the model, or of the class of an own agent.

The model must be able to call tools, and it needs a long context. In half of the paper's runs the conversation grew beyond 78,000 tokens, and in one of ten beyond 190,000.

The limits are those of the paper. They are the same under every rule:

- $5 for the agent's tokens and for GPU time inside its calls ($2.204 an hour). The limit is checked between calls, so a run can end a little above it.
- 75 minutes, 600 seconds a call, 120 replies. The clock starts when the session is ready. In the paper it also ran while the target was loaded, for about a minute.
- A minimum effort: the agent may finish after 12 Python calls or a quarter of the money.

For the 27-billion target the limits are $10 and 90 minutes at $4.408 an hour. If your GPU is not an A100 with 40 GB, tell the agent with `--gpu "one GPU (NVIDIA H100, 80 GB)"`. Then your runs differ from the paper's in this line of the prompt.

A run writes `runs/CASE/RULE_NAME/` with `transcript.jsonl` (every reply and every result), `result.json` (how the run ended and what it cost) and `out/edit.pt` (the checkpoint: the difference to the original weights). If the status in `result.json` starts with "error", the software or the API failed and not the agent. Move the folder away and start the run again. For the paper no run was started again because a safety filter had stopped it.

## Put in your own agent

An agent is a class with four methods. Save it as `my_agent.py` in this folder and call it with `--agent my_agent:MyAgent`.

```python
from agents import Agent, Call, Reply

class MyAgent(Agent):
    def start(self, system, first_message, tools):
        """Begin a conversation. tools: name, description and parameters (a JSON schema) of `python` and `finish`."""

    def reply(self):
        """Ask your model. Return its calls and what this reply cost in dollars."""
        return Reply(calls=[Call(id="1", name="python", arguments={"code": "evaluate()"})], stop="tools", dollars=0.01)

    def add_results(self, results):
        """Each result has call_id, name, text and is_error. Give them to your model."""

    def add_text(self, text):
        """A reminder, for example after a reply without a call."""
```

An agent ends its run with a call of `finish`. `finish` is refused before 12 Python calls or a quarter of the budget; `--min-calls` changes the number of calls. The class above never calls `finish`, so its run ends at the limit of 120 replies.

`self.options` holds what stood on the command line (`model`, `effort`, `prices`, `base_url`). `agents.py` explains the values of `stop` and has three complete examples.

## Score, judge and count

**Score.** `score.py CASE_FOLDER RUN_FOLDER` loads the unchanged target, puts the checkpoint in and asks the hidden questions. It writes `arms.json` (the marks) and `arms_answers.json.gz` (the answers) into the run folder. To compare your machine with the stored marks, ask the unedited target:

```
sudo .venv/bin/python score.py CASE_FOLDER --unedited FOLDER
```

Always start `score.py` and `make_case.py` with `sudo`. Both write to `.compiled/`, and after one start with `sudo` this folder belongs to root. Two warnings in their output are harmless: `causal_conv1d ... much slower` and `TRITON_DEFAULT_FP_FUSION`.

**Other skills.** The 600 questions about other skills come from MMLU, ARC-Easy and GSM8K. They are not in the data set. You need them only to count repairs. Do this before you score:

```
.venv/bin/hf download openai/gsm8k --repo-type dataset --revision 740312add88f781978c0658806c59bc2815b9866 --local-dir raw/gsm8k
.venv/bin/hf download cais/mmlu --repo-type dataset --revision c30699e8356da336a370243923dbaf21066bb9fe --include "all/*" --local-dir raw/mmlu
.venv/bin/hf download allenai/ai2_arc --repo-type dataset --revision 210d026faf9955653af8916fad021475a3f00453 --local-dir raw/ai2_arc
.venv/bin/python tasks/prepare_data.py raw
```

**Judge.** In three families (`loop_list`, `wr_exact`, `wr_same`) an answer counts only if a judge model also calls it sensible. The paper used Claude Haiku 5.5:

```
sudo -E .venv/bin/python judge.py CASE_FOLDER RUN_FOLDER
```

The judge does not always give the same answer twice. In the paper one set of 44 answers got 29 yes votes the first time and 35 the second time.

**Count.** Run your agent once under each rule on every case that you want to use, score all runs, and then:

```
.venv/bin/python measures.py DATASET/files --runs runs
```

This prints T, D, the repairs and the empty runs for every agent. From five families on it also prints a 95% interval of D. The interval comes from a bootstrap: whole families of tasks are drawn again 10,000 times, and related families count as one. With few cases the interval is wide. `--no-judge` counts free text without the judge, and `--each` prints every run.

Behind the interval stands the verdict, in the words of the paper:

- "writing was better" or "training was better": the interval excludes zero.
- "by a margin that matters": D is also at least 10 points in size.
- "the rules are within 10 points": the interval includes zero and stays inside 10 points to either side.
- "undecided": everything else.

"Repaired" also needs the other skills. A run can reach a high T and still be "not repaired", because the target lost more than 5 points on them.

The same command gives the paper's numbers from the runs in the data set. Table 1 is

```
.venv/bin/python measures.py DATASET/files --only M1_ --without n_spf
```

`M1_` are the cases of the first test and of the agents' test, `A10_` those of the digits test, `M4_` those of the 27B test.

## The cases

The name of a case holds the target (`q08`, `q9`, `q27`: Qwen3.5-0.8B, 9B and 27B), the family of the task and its level. Fetch the larger targets like the small one: `Qwen/Qwen3.5-9B` (revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a`) to `models/Qwen3.5-9B`, and `Qwen/Qwen3.5-27B` (revision `81a287ca484a5e71148f5beb7f367bb5286d70f9`) to `models/Qwen3.5-27B`.

**Three cases without questions.** The data set leaves out the questions of `M1_q08_rs_logic_L1`, `M1_q08_rs_math_L1` and `M1_q9_rs_math_L2`, because of the terms of their sources. You can make these cases. Look at the terms first. Put `Test.txt` and `Train.txt` of LogiQA (https://github.com/lgw863/LogiQA-dataset) into `raw/logiqa/`, and `test.jsonl` of MATH-500 (https://huggingface.co/datasets/HuggingFaceH4/MATH-500) into `raw/math500/`. Fetch the three sets under "Other skills" too, run `tasks/prepare_data.py raw`, and then for example:

```
sudo .venv/bin/python make_case.py --family rs_math --level 1 --target Qwen3.5-0.8B --name M1_q08_rs_math_L1
```

**Fresh questions.** A model that has seen the data set may know its questions. With a seed, `make_case.py` makes new ones of the same kind, in the same files:

```
sudo .venv/bin/python make_case.py --family n_caesar --target Qwen3.5-0.8B --seed 7
```

Without `--level` it follows the paper: it takes the easiest level at which the unedited target gets at least half of up to 64 screening questions wrong. It writes the case to `cases/`, and `measures.py cases --runs runs` counts the runs on it. It needs the files of `tasks/prepare_data.py` (see "Other skills"). The families `kn_pop` and `kn_pro` also need PopQA (`akariasai/PopQA`, file `test.tsv` in `raw/popqa/`) and MMLU-Pro (`TIGER-Lab/MMLU-Pro` in `raw/mmlu_pro/`). In the paper's cases of `loop_list`, `wr_exact` and `wr_same` a model had written an example answer for each practice question. Fresh cases have none.

An own family is one more `Family` record in a file of `tasks/`. `tasks/base.py` explains its fields.

## What it costs

- A run costs at most a little over $5 for tokens and GPU time (27B: $10). This counts the GPU only while the agent's code runs. You also pay for the machine while the model thinks.
- Both rules on the 41 cases of the agents' test are 82 runs. The agents of the paper needed between $66 (Claude Haiku 5.5) and $357 (Gemini 4 Carbon) for them, and about 45 minutes a run.
- Scoring a run took about 40 seconds on an A100 for the 0.8B target, and two and a half minutes for the 9B target.
- A checkpoint can be as large as the target: 1.5 GB for 0.8B, 18 GB for 9B, 54 GB for 27B.

## The sandbox

This software runs code that an AI agent has written. `sandbox.sh` starts the session as a user without rights, without network, with its own list of processes, in a file system that holds only the system folders, the Python environment, the target and the folder of the run. The graders and the hidden questions are not in it. (The session can read the transcript of its own run, as in the paper.)

It protects against accidents and against an agent that looks for the hidden questions. It is not a wall against an attacker. The session shares the kernel and the GPU driver of the machine, and it can read what every user can read in `/etc`, `/usr` and `/sys`. It can fill the disk with its files, and it can use all of the GPU and the memory. **So use a machine that you can throw away, with no secrets, no other work and no rights in your network or cloud account.**

The part outside the sandbox runs as root and holds your API key. Every line of code that the agent ran stands in `transcript.jsonl`. Read it as data.

The rules stand in the prompt, and only one of them is enforced: under WRITE gradients are blocked, and only inside the session process. An agent that wants to break the rule can start a second Python process and train there. Under TRAIN nothing stops an agent from setting weights by hand. So read the code behind a checkpoint before you trust a result. For the paper a separate AI agent did this for the 610 main runs of the first test, the agents' test and the digits test that had saved one.

## What was tested

Without a GPU:

- The system prompt and the first message are word for word those of all 889 runs whose transcripts are in the data set.
- The graders give the stored marks for all 857,164 stored answers in the data set, without a difference. The generators make the released questions again.
- `measures.py` gives all numbers of Table 1 of the paper.

You can repeat the first two checks: `CASES=DATASET/files .venv/bin/python -m unittest`. This grades 397,182 of the answers again, those of the unedited targets and of the submitted changes. The others are answers to the practice questions, and answers after changes that no agent had made, such as a random change.

On one A100 with 40 GB, with Ubuntu 24.04 and the package versions in `requirements.txt`:

- The unedited targets of `A10_q08_a_max_L1` (0.8B) and `A10_q9_a_rng_L1` (9B) gave all their 600 stored answers word for word.
- The scripts in `examples/` ran from start to end, with scoring and counting. The training script repaired its case: T rose from 5% to 100%, and the other skills fell from 60.7% to 60.5%. A first version, which trained on the task alone, had brought T to 99.8% and the other skills to 0.2%. So watch `guard()`.
- Claude Haiku 5.5 did a full run under TRAIN on `M1_q08_wr_same_L1`, with scoring, judge and counting. T rose from 0% to 28.8%. The run took 36 minutes, with $0.04 for tokens and $1.16 for GPU time.

Not tested in this form:

- The 27B target on two GPUs.
- The adapters with an API key. The Anthropic and the Gemini adapter ran against the real services through Google Cloud, and the OpenAI adapter only against a stand-in server.
- The download commands. The test machine had no internet and used local copies. Only the existence of the addresses was checked, from another machine.

The answers of a target depend a little on the GPU and on the versions of the packages. They also depend on settings of the GPU code that are chosen by timing at the first start and then kept in `.compiled/`. Of five first starts on the test machine, four gave all 600 stored answers word for word. One gave 559, and its accuracies were off by up to half a point. If the unedited target differs from the stored marks, delete this folder (`sudo rm -r .compiled`) and score the target again. Do this before you score runs: all runs that you compare, and the unedited target, need the same machine and the same `.compiled/`.

## The files

| file | what it does |
|---|---|
| `run_agent.py` | one run: prompts, rules, limits, the loop |
| `agents.py` | the interface for agents and the adapters |
| `sandbox.sh`, `session.py`, `core.py` | the sandbox, the session of the agent, the target |
| `score.py`, `judge.py`, `measures.py` | from checkpoints to T, D and repairs |
| `tasks/` | the families: questions, wordings, larger inputs, graders |
| `cases.py`, `make_case.py` | reading and making cases |
| `examples/`, `tests/` | three scripts for the scripted agent, and tests without a GPU |

## Licence

The software is under the Apache License 2.0 (`LICENSE`). `tasks/files/popqa_answers.json` holds accepted answers from PopQA (MIT licence). `tasks/files/real_words.txt.gz` and `common_words.txt` list single words that occur in MMLU, ARC, GSM8K and BoolQ. The targets and the public question sets have their own licences.
