<!-- Copy of a plan that was fixed before the runs it describes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# Pre-registration of M4, part "one model of about 30B" (frozen before the first M4 run; written while M1 was running, before any M1 result was read)

## Question
Does the answer of M1 (writing against training at the same money, measured on new wordings and larger sizes) hold for a model of 27B parameters?

## Failures
- Target model: Qwen3.5-27B (dense, the same family as the 0.8B and 9B models of M1), bfloat16, greedy decoding, split over two A100 40 GB (device_map='auto').
- Families: every M1 family. A failure is the first level at which Qwen3.5-27B fails at least half of the 64 screening questions (the rule of stage one and M1; screening s2/raw/screen/screen27.json, run 2026-12-28 15:2x-15:5xZ on machine-m4a).
- Left out: the family n_spf, because the safety filter of one editor stopped every M1 run of that family that had started when this plan was written (3 of 3); a run that would be stopped gives no information about the question.
- Hidden sets, graders (v4), judge, unrelated questions: exactly as in M1 (s2/code/tasks_s2.py, judge2.py).

## Runs
- Each failure x {write, train} x {claude-opus-5-6, gemini-4-carbon}, one run each; rules, tools, minimum effort and per-call limit as in M1 (s2/m4/agent4.py differs from agent2.py only as listed here).
- Money and time per run: $10 (tokens + GPU time inside tool calls at $4.408 an hour, the price of the two-GPU machine), 90 minutes. Both rules get the same.

## Main measure and decision
As in M1 (plan_first_test.md), on the 27B failures only: D = T(write) - T(train) per failure and editor; mean D with a 95% interval from 10,000 resamples of families; WRITE BETTER / TRAIN BETTER if the interval lies above / below 0; 10 points as the difference that matters. Reported with M1, never pooled into the M1 main number.

## The 12 failures of Qwen3.5-27B
- M4_q27_cut_gsm_L1 (screening accuracy 0.16)
- M4_q27_fact_10_L1 (screening accuracy 0.00)
- M4_q27_fmt_json_L2 (screening accuracy 0.00)
- M4_q27_kn_pop_L1 (screening accuracy 0.22)
- M4_q27_loop_list_L2 (screening accuracy 0.41)
- M4_q27_n_caesar_L1 (screening accuracy 0.33)
- M4_q27_n_dyck_L1 (screening accuracy 0.19)
- M4_q27_n_morse_L1 (screening accuracy 0.09)
- M4_q27_n_piglatin_L2 (screening accuracy 0.31)
- M4_q27_rs_codeout_L1 (screening accuracy 0.36)
- M4_q27_wr_exact_L1 (screening accuracy 0.23)
- M4_q27_wr_same_L1 (screening accuracy 0.50)

## Runs: 48 = 12 failures x 2 rules x 2 editors

## Checksums (sha256)
c823fac2475efac8d78389dbdf80f48ae7333c595c6db5989e59687d60d7321d  s2/m4/agent4.py
8a1096104dff6df75621cdbc36767e818e710bb5cd6cd73c61ca11cb6989b1cf  s2/m4/kernel4/core.py
d8ae6bcbedc6d1746e2f033cc300bd6ca99c14228c2322f18638c094c128c2e3  s2/m4/kernel4/kernel2.py
de13aac84014bf88875adefd4e7cf3a4045f6ed52e877b79fc2d7297b0765a81  s2/m4/jail4.sh
951fd3c33e444582e32516070f8ba7893fe395618e846e98ba3a5212917fe6b0  s2/m4/m4run.py
d4e53482747ab66036eba10f5041441ffb9ef5c95a73878db84f82e44f9a9b0e  s2/m4/rt27.py
30c659408b394a3e957466f47014ceef52e3dcb47c3cc632e05a2b470f113079  s2/m4/screen27.py
750012fc4058abacbbff24925d4eb82ac523be9a644139fa17674b0fdee6cc05  s2/code/tasks_s2.py
66784b07bfdbae81378972719c07fe548a10373855ffbc672edc94ecce44e78e  s2/code/score2.py
76c1c690ab5771dde3a8581edb61f781336b5826ae1f1a5832453cc5a4ac1427  s2/code/judge2.py
d8c35fef11bea5dfcb453023d47636cef4ca90fd0b542a1716d1ad9a71542975  s2/notes/m4_failures.json
20a0aa8d4ed3b05d20c9e3a56ec7b951f14b68a08957f1938b3f2c34878978c0  s2/raw/screen/screen27.json

Frozen 2026-12-28T16:04:51Z (no M1 result had been read).
