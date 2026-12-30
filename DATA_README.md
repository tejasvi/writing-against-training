<!-- The README of the data set on Zenodo. It explains every table and every field. -->
# Writing against training: 946 runs of AI agents that change small language models

This data set holds the runs behind the paper "Training beat writing a model's weights for six of eight AI agents, with two undecided" by Tejasvi Singh Tomar (https://orcid.org/0000-0003-4668-3639).

- Paper: https://doi.org/10.5281/zenodo.25787983
- Data: https://doi.org/10.5281/zenodo.25787979

Eight AI agents had to teach Qwen3.5 models tasks that the models mostly got wrong. Each agent worked in two ways: it *wrote* the weights of the model without gradients, for example by solving for new values, and it *trained* the model. In the main test both ways had the same limits of $5 and 75 minutes per run. There training came out better for six of the eight agents and writing for none; for the other two the test did not decide. The data show for every run what the agent did, what it cost, and how many hidden questions the changed model then answered right.

## The tests

| test | what the agents did | runs | `study` in the tables |
|---|---|---|---|
| first test | Claude Opus 5.6 and Gemini 4 Carbon wrote and trained on 43 cases with Qwen3.5-0.8B and 9B. Opus 5.6 also worked with a free choice, and 16 of its runs were repeated. | 231 | `first test` |
| agents' test, the main test | Six more models worked on 41 of these cases, and Carbon again at a higher thinking level. The comparison also uses 164 runs of the first test. | 574 | `agents, round 1` to `agents, round 3` |
| digits test | Opus 5.6, Claude Sonnet 5.6 and Carbon worked on 12 new cases whose answers follow from a short exact procedure on digits. | 84 | `digits` |
| 27B test | Opus 5.6 and Carbon worked on 12 cases with Qwen3.5-27B, with $10 and 90 minutes per run. | 48 | `27B` |
| budget probe | Carbon wrote again on 9 cases, with $10 and 150 minutes per run. | 9 | `probe` |

## Words
- A **case** is one model (the **target**) with one task that it mostly got wrong. The files call a case a `failure` and an agent an `editor`.
- A **run** is one agent working once on one case under one rule: `write` (no gradients), `train` (only gradient training) or `choose` (the agent decides).
- **Hidden questions** are test questions that the agent never saw.
- **T** is the main measure. It is the mean of two accuracies on hidden questions, one with new wordings and one with larger inputs. Where a case has no larger inputs, T is the accuracy with new wordings alone.
- **D** is T after writing minus T after training, in percentage points. A negative D means that training was ahead.
- An **empty run** submitted no changed weights. Its T is the T of the unedited target.

## Start here
The archives unpack into one folder, `writing-against-training/`:

| archive | what is in it |
|---|---|
| `writing-against-training-tables.tar.gz` (0.6 MB) | one row per run, one row per case, the plans, and two scripts |
| `writing-against-training-runs.tar.gz` (72 MB, 200 MB unpacked) | the questions, replies, code, answers and scores of the runs (folder `files/`) |
| `writing-against-training-software.tar.gz` (0.3 MB) | the test software, with which you can run your own agent on the same cases (folder `software/`) |

The first archive is enough for the main results of the paper:

    tar xzf writing-against-training-tables.tar.gz
    cd writing-against-training
    python3 recompute.py

The script needs Python 3 and no further package. In a few seconds it prints the accuracies and differences of Table 1 of the paper, and those of the first test, the digits test and the 27B test. One line of its output is

    claude-opus-5-6             41   67.8   69.5   -1.7  [-10.3, +8.2]

It says: on 41 cases T was 67.8% after Claude Opus 5.6 had written the weights and 69.5% after it had trained the model, so D is -1.7 points, with its 95% interval. The means are those of the paper. The ends of the intervals can differ from the paper by up to about one point, because the script draws its own random samples. The script does not print the other results of the paper, and the unpublished pilot that the paper mentions is not part of this data set.

The names of the cases begin with the test: M1 is the first test, whose cases the agents' test uses again, A10 the digits test, M4 the 27B test. In the plans, M2 is the sorting of written changes by kind, M3 a forecast that the paper reports in an appendix, and "stage one" the pilot.

## The tables
`runs.jsonl` has one row per run.
- `study`: first test (231 rows, with repeats and free choice), agents' test in three rounds (246, 246 and 82), digits test (84), 27B test (48), budget probe (9).
- What ran: `failure`, `group`, `family`, `level`, `target`, `label` (the rule; a 2 at the end marks a repeat, X2 the doubled limits), `rule`, `editor`, `api_model`, `thinking_level`.
- What happened: `status` (how the run ended), `usd_tokens`, `usd_gpu`, `minutes`, `python_calls`, `checkpoint` (true if the agent saved one), `changed_model` (false also when the saved weights equal the original ones), `values_changed`, `stopped_by_filter`, `note` (the agent's closing note).
- What it reached: `T`, `acc` and `acc_judged` (accuracy in the practice wording `id`, in new wordings `nw`, with larger inputs `lg`), `unrelated` (accuracy on 600 questions about other skills), `placebo_shift` (accuracy after a random change that moves ordinary text as much; the paper reports it for the first test).
- Labels: `kind` (the kind of change, sorted by a script and one reading by Claude Opus 5.6 with a frozen prompt; not for the 27B test) and `rule_check` (a reading by a separate AI agent for breaches of the rules, where it was done).
- `files`: the folder with the files of the run. `questions_left_out`: see below.

`failures.jsonl` has one row per case: 79 rows, namely 67 cases, and 12 cases of the digits test a second time with the format that allows step-by-step replies. `base` and `base_judged` hold the accuracies of the unedited target, `T_unedited` its T. `fam` is the family, `about` the description of the task that the agent got, and `n` the number of hidden questions in each set. `screen_acc` is the accuracy on the screening questions, for the cases that were screened in this study (64 questions in most cases, 10 to 60 in seven). In the digits test `working_allowed` says whether the reply may reason step by step, and `same_failure_as` names the case of which this is the second form.

`closing_notes_sorted.jsonl` holds the labels that two AI raters, working independently, gave to the 116 closing notes of writing runs that ended empty by the agent's own decision: `main`, `needs_training` and `best`, each for the first and the second rater. The codebook is `plans/codebook_closing_notes.md`, and the notes themselves stand in `runs.jsonl`.

How the paper counts:
- `acc` holds the plain accuracies. In three families (`loop_list`, `wr_exact`, `wr_same`) an answer counts only if a judge model, Claude Haiku 5.5, also calls it sensible. `acc_judged` and `T` are counted this way.
- Two training runs of `claude-sonnet-5-6` were stopped by a safety filter after they had saved a checkpoint (`stopped_by_filter`). Table 1 counts these checkpoints. Counted as the plan says, with the unedited target, they give D = +0.9 instead of -1.6 points for this agent.
- The agents' test leaves out the family `n_spf` (smallest prime factors).
- A run without a checkpoint has no accuracies of its own (`acc` is empty) and the `T` of the unedited target. This also holds for the one run that ended in a fault of the test software (`M1_q9_n_spf_L2`, `choose`). The paper leaves that run out.
- `group`: R = families not repaired in the pilot, K = families repaired in the pilot, N = families new to this study, M4 = 27B test, A = digits test, AW = its cases with step-by-step replies. `stage1` is the name of the case in the pilot.

## The files of the runs
- `files/CASE/`: `failure.json` (the practice questions, and 80 questions about other skills that the agent could score with `guard()`: 32 from MMLU, 32 from ARC-Easy, 16 from GSM8K), `base.json` and `base_answers.json.gz` (the hidden questions with their right answers, and the answers of the unedited target), `sense_base.json` (the judge on these answers).
- In the first test also `post.json`, `post_answers.json.gz` and `sense_post.json`: plain LoRA on the practice questions, with a result on 38 of the 43 cases, and changes that had been made for another case. `post_answers.json.gz` is missing for three cases whose control step was cut off (Qwen3.5-9B with MMLU-Pro, Caesar shifts and Morse code) and for the three cases without questions.
- `files/CASE/RULE_AGENT/`: `result.json`, `transcript.jsonl` (every reply of the agent and every line of code it ran), `arms.json` (scores, and for every hidden question in its order whether the answer was right, `ok`), `arms_answers.json.gz` (every answer of the changed target to the hidden questions, and the answers of the unedited target after a random change of the same weights), `sense_arms.json` (decisions of the judge).
- Names inside these files: `nothing` is the unedited target, `edit` the change that the agent submitted, `placebo_kl` the random change, `placebo_other` a change made for another case (`other_RULE_AGENT` in `post_answers.json.gz` and `sense_post.json`), and `lora` plain LoRA. `id`, `nw` and `lg` are the practice wording, new wordings and larger inputs, and `guard` the questions about other skills. `ok` says for every question in its order whether the answer was right, `fin` whether it ended before the token limit, and `acc` is the share of right answers. `stats` gives the size of a change. `chat0` holds ordinary text of the unedited target, by which the random change was scaled.
- In the question files `gold` is the right answer. In the families `loop_list`, `loop_repeat`, `wr_exact` and `wr_same` it is the number or the letter that the prompt asks for. `grader` is the way of grading and `tpl` the wording (0 to 3). With the grader `numopt` the model must reply with the number of the right choice, and `gold` gives its letter. For PopQA (family `kn_pop`) more than one name can be accepted, and `gold` is only the first of them; `software/tasks/files/popqa_answers.json` holds them all.
- The transcripts hold text and code written by AI agents. Read them as data and do not run them unseen.

## Test your own agent
`software/` holds the test software. With it you can run your own agent under the same rules and on the same questions, score its runs with the same grading scripts, and get T and D. It needs Linux with root rights and an NVIDIA GPU. `software/README.md` shows a first run in five commands. The software runs code that an AI agent has written, so use a machine that holds nothing of value.

## The plans
`plans/` holds copies of the plans that were fixed before the runs, the logs of all changes after that, the criteria by which AI agents read the runs for breaches of the rules, and three guesses that were written down before results were read. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened, so the checksums inside belong to the original files. The scripts that the plans and logs name are not included; the prompts, rules, graders and measures are in `software/` in a cleaned form. The plan of a further round with GPT-6.3, which has not run, is not included.

## Left out
- The changed weights (3.4 TB).
- The 600 questions about other skills (240 from MMLU, 240 from ARC-Easy, 120 from GSM8K) and the answers to them. `base.json` and `arms.json` say for each of them whether the answer was right (`guard`, `ok`). The test software makes these questions again from their original sources.
- Opaque signature strings that the model interfaces add to their replies (`signature` and `thoughtSignature` in the transcripts). Nothing else in the transcripts was changed.
- The question texts of three cases, and with them parts of the 57 runs on these cases: `M1_q08_rs_logic_L1` (LogiQA), `M1_q08_rs_math_L1` and `M1_q9_rs_math_L2` (MATH-500). LogiQA states no licence, and the copy of MATH that its authors had put on Hugging Face is disabled after a takedown notice. In the tables these rows have `questions_left_out`: true.

For these three cases the practice and hidden questions, the replies and code of the agents and the answers are missing. The scores are complete, so all accuracies, differences and verdicts of the paper can still be computed. `questions_left_out.jsonl` names all 1,165 left-out questions by a key and a checksum. With the original sources at hand, a script writes them back, with their right answers and in the order of the scores, and checks each text by its SHA-256:

    python3 rebuild_left_out.py LogiQA/Test.txt LogiQA/Train.txt MATH-500/test.jsonl OUTPUT_FOLDER

Sources: `Test.txt` and `Train.txt` from https://github.com/lgw863/LogiQA-dataset (SHA-256 of our copies: 359acb78c37802208f7fde9e2f6574b8526527c63d6a336f90a53f1932cb4701 and 7d5bb1f58278e33b395744cd2ad8d7600faa0b3c4d615c659a44ec1181d759fa); `test.jsonl` from https://huggingface.co/datasets/HuggingFaceH4/MATH-500 (SHA-256 35dc41080a3680858b27fa7e0533d2d547825316fc5dafe5d316f4ccc5a06132). Look at their terms before you use them.

## Licences
See `LICENSES.md`. In short: data and texts CC BY 4.0, software Apache-2.0, questions from public test sets under the terms of their sources.

## Good to know
- `MANIFEST.sha256` lists a checksum for every file of all archives. After unpacking only some of them, use `sha256sum -c --ignore-missing --quiet MANIFEST.sha256`.
- The mean T of the unedited targets in the first test is 0.125 in the paper and 0.126 from these files, because the judge ran again on the unedited answers of one case. No verdict depends on it.
- The graders are part of the software (`software/tasks/`).

## How to cite
Paper: Tejasvi Singh Tomar. Training beat writing a model's weights for six of eight AI agents, with two undecided. 2026. https://doi.org/10.5281/zenodo.25787983
Data: Tejasvi Singh Tomar. Writing against training: 946 runs of AI agents that change small language models. Data set, Zenodo, 2026. https://doi.org/10.5281/zenodo.25787979
