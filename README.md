# Writing against training

An AI agent can teach a small language model a task in two ways. It can write new weights directly, without gradients, or it can train the model. This repository compares the two ways, with the same limits on cost and time for both.

It holds the test software and the result tables of the paper [Training beat writing a model's weights for six of eight AI agents, with two undecided](https://doi.org/10.5281/zenodo.25787983). With it you can

- recompute the main results from the released scores, in one second, and
- test your own agent on the same cases, under the same rules and with the same grading.

## The result

Eight agents worked on the same 41 cases. A case is a small Qwen3.5 model with one task that it mostly got wrong. Each run had $5 and 75 minutes. T is the accuracy of the changed model on hidden questions with new wordings and with larger inputs. The unchanged models reach 12.9%. A run that submitted no change counts with the unchanged model. This was so in 165 of the 369 writing runs and in 45 of the 369 training runs.

| agent | T after writing | T after training | writing minus training (points) | 95% interval | |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | 21.2% | 55.3% | −34.1 | −48.5 to −21.7 | training better |
| Claude Sonnet 5.6 | 52.1% | 53.7% | −1.6* | −16.0 to +12.7 | undecided |
| Claude Opus 5.6 | 67.8% | 69.5% | −1.7 | −10.1 to +7.9 | undecided |
| Gemini Helium | 34.7% | 63.7% | −29.0 | −44.1 to −16.2 | training better |
| Gemini 4 Neon | 35.4% | 68.3% | −32.9 | −49.6 to −19.1 | training better |
| Gemini 4 Carbon | 35.7% | 67.4% | −31.6 | −46.8 to −18.7 | training better |
| Claude Sonnet 5.5 | 30.4% | 60.7% | −30.4 | −44.1 to −18.8 | training better |
| Gemini 4 Carbon, level "medium" | 36.1% | 67.2% | −31.1 | −44.7 to −19.7 | training better |
| Gemini 3.8 Flash | 23.9% | 48.8% | −24.9 | −36.7 to −15.3 | training better |

Training was better for six of the eight agents, and writing for none. For Claude Opus 5.6 and Claude Sonnet 5.6 the test did not decide. (Gemini 4 Carbon ran at two levels of thinking.)

\* As the plan counts two training runs that a safety filter had stopped, the difference is +0.9.

This prints the table again from the scores, and the results of the paper's other tests. It needs Python 3 and no further package:

```
python3 recompute.py
```

The ends of its intervals can differ from the table by up to about one point, because the script draws its own random samples.

## Test your own agent

You need Linux with root rights, an NVIDIA GPU (we used an A100 with 40 GB and driver 580), Python 3.12 and about 8 GB of disk, plus up to 1.5 GB for each run with the smallest target. On Ubuntu, `sudo apt install python3-venv python3-dev gcc` installs what is missing. **The software runs code that an AI agent has written, so use a machine that holds nothing of value.** The [README of the software](software/README.md) says what the sandbox protects against and what it does not.

Clone this repository and run the commands in its folder.

1. Fetch the questions from Zenodo (72 MB, 200 MB unpacked). They go into the folder `files/`, next to `software/`, together with the runs of the paper.

   ```
   curl -L -o runs.tar.gz "https://zenodo.org/records/25787979/files/writing-against-training-runs.tar.gz?download=1"
   tar xzf runs.tar.gz --strip-components=1
   ```

2. Install the packages, the smallest target model and the user for the sandbox.

   ```
   cd software
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   .venv/bin/hf download Qwen/Qwen3.5-0.8B --revision 2fc06364715b967f1860aea9cf38778875588b17 --local-dir models/Qwen3.5-0.8B
   sudo useradd --create-home agent
   ```

3. Let an agent work on one case under both rules, score both runs and compare them. Each run can take up to 75 minutes. Here the agent is Claude Haiku 5.5 through its API.

   ```
   export ANTHROPIC_API_KEY=...
   for rule in write train; do
     sudo -E .venv/bin/python run_agent.py ../files/A10_q08_a_max_L1 --rule $rule --agent anthropic --model claude-haiku-5-5 \
         --effort high --prices 0.10 0.50 0.01 0.125 --long-prices 100000 0.50 2.50 0.05 0.625
     sudo .venv/bin/python score.py ../files/A10_q08_a_max_L1 runs/A10_q08_a_max_L1/${rule}_claude-haiku-5-5
   done
   .venv/bin/python measures.py ../files --runs runs
   ```

Other agents:

- `--agent gemini` is the Gemini API. `--agent openai --base-url ADDRESS` is any server with the chat completions interface of OpenAI, for example vLLM.
- An agent of your own is a class with four methods, called with `--agent my_agent:MyAgent`. See ["Put in your own agent"](software/README.md#put-in-your-own-agent).
- Without any API, `--agent scripted --script examples/train_example.py` plays an agent under the rule `train`.

One case says little. The paper's main test has 41 cases under both rules, which makes 82 runs. Its agents needed between $66 and $357 for them, and no run cost more than $6.07. The machine also costs money while the agent's model thinks. Of the 41 cases, 18 need the larger target Qwen3.5-9B, six need a judge model, and three have no questions in the data set and must be made first. The [README of the software](software/README.md) explains all this.

We ran these steps with local copies of the packages and of the target, and reached the APIs through a cloud project. The downloads and the direct API keys are not tested. See ["What was tested"](software/README.md#what-was-tested).

## What is here

| file or folder | what it is |
|---|---|
| `software/` | the test software: prompts, rules, limits, sandbox, tasks, graders, measures |
| `runs.jsonl` | one row for each of the 946 runs: scores, costs, how it ended, the agent's closing note |
| `failures.jsonl` | one row for each case |
| `recompute.py` | prints the main results from these two tables |
| `plans/` | the plans that were fixed before the runs, and the logs of all changes after that |
| `closing_notes_sorted.jsonl` | why writing runs ended without a change, sorted by two AI raters |
| `questions_left_out.jsonl`, `rebuild_left_out.py` | checksums of the questions of three cases, which are left out because it is not clear that they may be copied, and a script that restores them from their sources |
| `DATA_README.md` | the README of the data set; it explains every table and field |
| `MANIFEST.sha256` | checksums of all files, also of the runs from Zenodo: `sha256sum -c --ignore-missing --quiet MANIFEST.sha256` |

The full record of the runs (questions, every reply and line of code of the agents, all answers; for three cases only the scores) is the data set on Zenodo: https://doi.org/10.5281/zenodo.25787979. SHA-256 of the archive with the runs: `4d3551456ee9912becacc5816d530ad87609dbd937a4b4fdcb2962ad75cbbe47`.

## Licences

The software and the scripts are under the Apache License 2.0, tables and texts under CC BY 4.0. Questions from public test sets keep the licences of their sources. `LICENSES.md` lists them.

## How to cite

Tejasvi Singh Tomar. Training beat writing a model's weights for six of eight AI agents, with two undecided. 2026. https://doi.org/10.5281/zenodo.25787983

Data and software: Tejasvi Singh Tomar. Writing against training: 946 runs of AI agents that change small language models. Data set, Zenodo, 2026. https://doi.org/10.5281/zenodo.25787979
