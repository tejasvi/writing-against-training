# Licences

| part | licence |
|---|---|
| tables, runs, plans and texts of this data set | Creative Commons Attribution 4.0 International (CC BY 4.0), full text in `LICENSE-CC-BY-4.0.txt` |
| `recompute.py`, `rebuild_left_out.py` and the folder `software/` | Apache License 2.0, full text in `LICENSE-Apache-2.0.txt` |

Some questions come from public test sets and keep the licences of their sources. They stand in `failure.json` and `base_answers.json.gz`, and agents print some of them in the transcripts.

| source | where in the files | licence as stated by the source |
|---|---|---|
| GSM8K (https://huggingface.co/datasets/openai/gsm8k) | families `rs_gsm`, `cut_gsm`; 16 questions about other skills in every `failure.json` | MIT |
| MMLU (https://huggingface.co/datasets/cais/mmlu) | family `kn_mmlu`; 32 questions about other skills in every `failure.json` | MIT |
| MMLU-Pro (https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) | family `kn_pro` | MIT (the authors' code repository carries Apache-2.0) |
| PopQA (https://github.com/AlexTMallen/adaptive-retrieval) | family `kn_pop`; accepted answers in `software/tasks/files/popqa_answers.json` | MIT |
| ARC-Easy (https://huggingface.co/datasets/allenai/ai2_arc) | 32 questions about other skills in every `failure.json` | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/) |

`LICENSES-third-party.txt` holds the licence texts of GSM8K, MMLU and PopQA with their copyright lines. MMLU-Pro and ARC state their licences on the pages named here. We changed the public questions only in form: we added an instruction on how to answer, and in the new wordings we rephrased this instruction (for PopQA also the question) and renumbered or reordered the choices.

The texts of the questions from LogiQA and MATH-500 are not included. All other questions were made for this study and fall under CC BY 4.0.

`software/tasks/files/` also holds three lists of single words, taken from MMLU, ARC, GSM8K, BoolQ and our own tasks, which generators and graders use.
