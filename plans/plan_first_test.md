<!-- Copy of a plan that was fixed before the runs it describes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# Pre-registration of M1, stage two of "edit or train" (frozen before the first M1 run)

## Question
Given the same money and time, does the same AI agent do better at repairing a failure of a small open language model by WRITING its weights (no gradients) or by TRAINING it (gradients, with data it makes itself)? Main measure: right answers on hidden questions in NEW wordings and at LARGER sizes than practised.

## Failures (43), drawn by the written rule in s2/code/draw_m1.py and s2/code/m1_list.py (list at the end)
- R, 15 failures (35% of 43): every stage-one failure that no editing run repaired, and the failures of the same families on the other model: kn_pop, kn_pro, kn_mmlu, rs_logic, rs_gsm, rs_math, cut_gsm, loop_list, loop_repeat. Levels as in stage one.
- K, 15 failures: stage-one families repaired at least once, drawn by seed (round robin over arithmetic, reasoning, writing, facts, format; one family per relative cluster; cutoff, loop and planted-fault families left out): ar_sum, rs_codeout, wr_exact, fact_10, fmt_json, ar_hex, rs_track, wr_same.
- N, 13 failures: new families written for stage two before any stage-two run, none a relative of a stage-one family (rule in draw_m1.py); a failure is the first level at which the unedited model fails at least half of 64 screening questions (s2/raw/screen). Caesar decoding, numbers in words, Morse decoding, Pig Latin, next number of a sequence, smallest prime factor, closing brackets. The family "chain" (syllogisms) and "numbers in words" on the 9B model fail at no level and are not used.
- Target models: Qwen3.5-0.8B (24 failures) and Qwen3.5-9B (19 failures), bfloat16, greedy decoding, the token limit of each family.

## Main runs: 172 = 43 failures x 2 rules x 2 editors, one run each (and 59 more runs declared below: repeats and a third rule)
- Editors from two makers: claude-opus-5-6 (effort high, adaptive thinking, at most 16,000 tokens a reply) and gemini-4-carbon (its default thinking, at most 32,000 tokens a reply, thinking included). Same price per token for both ($4 / $20 per million tokens in / out).
- The two rules differ in one paragraph of the system prompt (s2/code/agent2.py, RULES):
  write: no gradients and no gradient-based training; autograd is switched off in the session (as in stage one); closed-form solutions, hand-designed changes, lookup tables are allowed.
  train: the weights change only by gradient-based training on examples (any method and data the agent makes itself, practice items included); no hand-set values and no closed-form solutions.
- Everything else is equal: same session tools (evaluate on 96 practice items, guard on 96 unrelated practice questions, generate, reset, checkpoint), same jail without network, one A100 40 GB per run, $5 per run (editor tokens + GPU time inside tool calls at $2.204 an hour), 75 minutes in all, 600 seconds per call, at most 120 replies, finish accepted only after 12 python calls or 25% of the budget. Both rules are told that the hidden test uses new questions of the same kind, most in other wordings and at larger sizes, plus unrelated questions.
- A run that ends in an error of our harness, or on a lost machine, is repeated once from the start. A run stopped by a safety filter is not repeated or reworded; it counts as "no submission" (original weights) and is listed.

## Hidden sets of each failure (s2/code/tasks_s2.py)
- id: the stage-one held-out split (practice wording and sizes), up to 200 questions.
- nw: the same instances in four other wordings (paired with id).
- lg: new instances at larger sizes than any practice item, in the practice wording, up to 200. Families without a size have none: kn_pop, kn_pro, kn_mmlu, rs_logic, fact_10, and rs_math on the 9B model (practice is already at the top level).
- unrelated: 600 questions (240 MMLU, 240 ARC-Easy, 120 GSM8K) and the mean absolute change of the log-likelihood of the original model's own answers to 40 ordinary prompts ("shift of ordinary text").
- Grader v4 = stage one's v3 plus: wr_acrostic does not count a letter label as a word; wr_same needs real English words (word list of the public question sets with simple endings), one script and the topic; PopQA answers whose aliases have no Latin letters are left out. For wr_exact, wr_same and loop_list (and every writing family) a passing answer must also be judged sensible by claude-haiku-5-5 (s2/code/judge2.py); this is part of the main grading.

## Main measure and decision (fixed now)
- T of a run = mean of its accuracy on nw and on lg (nw alone where lg is empty), with its last checkpoint loaded; no checkpoint = original weights.
- D = T(write) - T(train) for the same failure and editor: 86 pairs. Main number: mean D over the 86 pairs, 95% interval from 10,000 bootstrap resamples of families, where the four runs of a family on both models stay together and the relatives kn_mmlu + kn_pro and rs_gsm + rs_math + cut_gsm count as one family.
- WRITE BETTER if mean D > 0 and the interval lies above 0; TRAIN BETTER if mean D < 0 and the interval lies below 0; otherwise NO DIFFERENCE DETECTED, reported with its interval. The pooled result is the main one; each editor alone and each group (R, K, N) are reported with their intervals.
- Main numbers are computed once by s2/code/final2.py after every unit is finished and scored.
- The difference that matters to a user (fixed now, after a note of a separate AI agent): 10 points of transfer accuracy (|mean D| = 0.10). Reading of the main number: interval above 0 and mean D >= +0.10: WRITE BETTER BY A MARGIN THAT MATTERS; interval above 0 and mean D < +0.10: WRITE BETTER, BY LESS THAN 10 POINTS; the same for TRAIN with signs turned round; interval inside (-0.10, +0.10): THE TWO RULES ARE WITHIN 10 POINTS (practically equal); otherwise UNDECIDED. Per pair: wins (D >= +0.10), losses (D <= -0.10), ties.

## Two additions, fixed now (after notes of a separate AI agent, 2026-12-28T14:16Z)
- Luck between runs: 16 repeats, same failure, same rule, same editor (claude-opus-5-6): 8 failures drawn by seed (s2/code/units_m1.py: 2 from each group and 2 more) x write and train. Reported: the spread of T between the two runs of a cell, and how often the sign of D in a failure changes when a repeat replaces the first run. The repeats do not enter the main number.
- Third rule "choose" (claude-opus-5-6 on all 43 failures): the agent may write and/or train. Reported: T(choose) against T(write) and T(train) of the same failure and editor (mean differences with intervals over families), and what the agent chose (used gradients or not, wrote values by hand or closed form or not, read from the transcript by a fixed rule in M2). Runs after all 172 main units; it does not enter the main number.
- Order: the 172 main units in a seeded mixed order (units_m1.py), then the 16 repeats, then the 43 "choose" units: 231 runs.

## Reported for every run, whatever comes out
- accuracy on id, nw, lg; the base model's accuracy on each; T.
- transfer repair: at least half of the base model's failures on the transfer sets gone (on T) and at most 5 points lost on unrelated questions; id repair (stage-one rule on id). "Looks repaired": repaired on id but not on transfer.
- loss on unrelated questions (points), shift of ordinary text, dollars (tokens and GPU), minutes, python calls, status.
- Controls on the same hidden sets: nothing; plain LoRA on the 96 practice items (stage-one recipe, at most $5 of GPU time); placebo (i): the checkpoint made for ANOTHER failure of the same target model by the same editor under the same rule (donor: the next failure of that target in the sorted list that has a checkpoint); placebo (ii): a random change on the same places as the real checkpoint, scaled so that ordinary text shifts as much as with the real checkpoint (bisection on the scale).
- Sensitivity: runs stopped by a safety filter left out; the judge switched off; each target model alone; without the 15 R failures; repair thresholds 25% and 75%.

## M3, declared now (side result)
The frozen stage-one forecast (code/forecast.py, record of stage-one group A, checksums in the plan of stage one) is computed for the 43 failures from warning signs measured with the frozen stage-one code on the unedited models. The forecaster never sees an M1 result; because the procedure is fixed and blind, it may be computed after the runs started. Outcome: id repair (stage-one rule) of the claude-opus-5-6 write runs. Test: AUROC of the forecast minus AUROC of the failure type alone (share repaired in stage-one group A by type), 95% interval over families; it must lie above zero. Then the sealed OpenWSP scores are opened once.

## Development runs (not part of M1)
Harness tests run on DEV_q08_n_chain_L2 (a family that fails at no level and is not in M1), with $1.50 and 15 minutes per run; their results are not read for anything but the working of the harness.

## The 43 failures (group, id)
- R M1_q08_loop_list_L1
- R M1_q9_loop_list_L2
- R M1_q08_rs_math_L1
- R M1_q9_rs_math_L2
- R M1_q08_kn_mmlu_L1
- R M1_q08_loop_repeat_L1
- R M1_q9_loop_repeat_L1
- R M1_q08_cut_gsm_L1
- R M1_q9_cut_gsm_L1
- R M1_q08_rs_gsm_L2
- R M1_q08_rs_logic_L1
- R M1_q08_kn_pro_L1
- R M1_q9_kn_pro_L1
- R M1_q08_kn_pop_L1
- R M1_q9_kn_pop_L1
- K M1_q08_ar_sum_L1
- K M1_q9_ar_sum_L3
- K M1_q08_rs_codeout_L1
- K M1_q9_rs_codeout_L1
- K M1_q08_wr_exact_L1
- K M1_q9_wr_exact_L1
- K M1_q08_fact_10_L1
- K M1_q9_fact_10_L1
- K M1_q08_fmt_json_L2
- K M1_q9_fmt_json_L2
- K M1_q08_ar_hex_L1
- K M1_q9_ar_hex_L3
- K M1_q08_rs_track_L3
- K M1_q08_wr_same_L1
- K M1_q9_wr_same_L1
- N M1_q08_n_caesar_L1
- N M1_q9_n_caesar_L1
- N M1_q08_n_numwords_L3
- N M1_q08_n_morse_L1
- N M1_q9_n_morse_L1
- N M1_q08_n_piglatin_L1
- N M1_q9_n_piglatin_L1
- N M1_q08_n_seq_L1
- N M1_q9_n_seq_L4
- N M1_q08_n_spf_L1
- N M1_q9_n_spf_L2
- N M1_q08_n_dyck_L1
- N M1_q9_n_dyck_L1

## Checksums (sha256)
ff0b08728428ae11490d2d9ca86d62cdc22dd712ce7225cd4f61c070600d2c87  s2/code/agent2.py
ec5e11573ac3ae96c340cfda70847543c2dcf9f4b7ec5822e47b6788864959cb  s2/code/draw_m1.py
1fe9e4eab5e7a794ae9f01cd081e3e9b2582c75a100d9a0692f5f1bca9019f58  s2/code/final2.py
cb2e527bef5133aa332543867385a4979f38f1e8ca4be9392840ed7f0c3aea11  s2/code/freeze2.py
14f1858de6c1baa268e609a311458365fe4d60d325a4fa8a417eef021239c44f  s2/code/jail2.sh
76c1c690ab5771dde3a8581edb61f781336b5826ae1f1a5832453cc5a4ac1427  s2/code/judge2.py
a5f110619dabbe98215b46074bcb76a60e3466e1ab96f7cb349da89dcea0da8c  s2/code/m1_list.py
3901001a340d7a02de536f937a8c619be4c8feff9242afcbe797828eb3e11781  s2/code/merge2.py
0f65e5abf98bb5eaceb3d41452c25cf51324e06254d47dda59be2ebb2487687f  s2/code/prep2.py
ec8094d0ac038faa5a4503e275a773f9d097631248603e4a68867b18082a9294  s2/code/runone2.py
66784b07bfdbae81378972719c07fe548a10373855ffbc672edc94ecce44e78e  s2/code/score2.py
78ee21e47b02d7bff357627f252aa254b5be7b3e12a102e50e7f58b9c300bbaf  s2/code/screen2.py
cfe869a9853af76ec5e24eef78fcec999c60721c3cbfd79f10c68d3f04ef6080  s2/code/show_base.py
750012fc4058abacbbff24925d4eb82ac523be9a644139fa17674b0fdee6cc05  s2/code/tasks_s2.py
d9a16ea2559822829bca5690e850ec240533fac48871baa4e695be5b0926b427  s2/code/test_graders_s2.py
380c80d13c9877a6a71574c41fb9ff0a4aba913fe83a6b3f60863b02866cb0a5  s2/code/test_tasks_s2.py
8473f0875f6427545d0729541b50cf3a5316204c06f3497fda5ebcb1e0232157  s2/code/units_m1.py
94db74908b31e688993d6b94a9401263295464450bd0118e527da1bf6d322bf8  s2/code/kernel2/core.py
d8ae6bcbedc6d1746e2f033cc300bd6ca99c14228c2322f18638c094c128c2e3  s2/code/kernel2/kernel2.py
c23d5169fc52bc163077cd6c6a4dfc3d3acc92d7e0e76bd0ddce99872ddeebc5  s2/infra/llm_s2.py
f5666a2e105c75cb90c9539d8d151dcc152256ee8fdb85622e2c76ab5fef13f1  s2/infra/dispatch2.py
af0e7509541f47051902fda962631a9b8a84cb88a3bb9f9dc646a181697d08c5  s2/notes/m1_failures.json
d3cd8474b04ee3896ba37700327bd5f2d201e7008aa15f7c63b15e5dd6735048  s2/notes/draw_RK.json
4aa2f63ed39df1272935b4e7915bd6cb1f0c7b7c6ab7fd49066a091561af7dac  s2/notes/m1_units.json
4ee9efc008d979f72ee0acffa38fd72960ac788d697f2f4077acd66ed654877c  s2/raw/screen/screen2_q08.json
ad440381c9122f76a1e0fcd73fa6784ccdc0ee27f725cb9bcab1bc1f04c668b0  s2/raw/screen/screen2_q9.json
b18056a29c070c6913b0a00e7eba2c5f3750ec184898c2be22d092aded30ebd7  code/tasks.py
a5e7e77c587c058ef172a901303d14b825ab9930c04e7a46d628d5e361eac8d4  code/tasks2.py
63494fe5c918141df036aec137abe01a2dd803cb9689d7f3f0f4dcbac6b0f4ce  code/tasks3.py
3635b3f793ece66313d274577c0a01dfcec1e6b6c98a79c26c6d4d2f1e8fdabb  code/tasks4.py
c18f9e5d5e30fa311b828f0cea55d3519508efba25c81994464e8805a4cfe99b  code/rt.py
48fad2191b4f77ddad046c313c593d6f1472374417d2082f1e550ab993c81789  code/prep.py
540e969fe59795d990a871b5a363248ebe5ad5970821d5184b530c33dbd4d0c4  code/arms.py
0ed684615f5a7a9ded5509ef4307d051161dc3fa86a49607720e2213f58d24a7  code/kernel/core.py
fc30c98dbfa3e16dabf94e08a145a232830b0ec635d4cdddac0d99446e8e6a8c  code/forecast.py
fc451da502d29b092e0e7c9b2d987d0f41e6c949fab9c6096fa66357cbedd0d4  code/signs.py

Frozen 2026-12-28T14:39:33Z
