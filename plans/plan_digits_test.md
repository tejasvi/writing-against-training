<!-- Copy of a plan that was fixed before the runs it describes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# plan_digits_test: does writing win where the answer follows from a short exact rule on digits?
Written on 29 December 2026, before any run of this test and before any score of the runs of plan_agents_round2 and plan_agents_round3 (going on) was read. Frozen by its sha256 in plan_digits_test.sha256; the
dispatcher starts no unit unless plan_first_test.md and this file match their sums. Changes after the freeze go to log_digits_test.md.

## Why
In the earlier tests one pattern stands out: of 20 family clusters, any agent's writing was ahead of its training by 10 points or more only in hexadecimal numbers and in sums, and only for Claude
Opus 5.6 (+0.60 and +0.38). That is a guess from four failures in two families, made after seeing them (s2/guesses_sums_hexadecimal.md). A separate AI agent proposed on 29 December to test it on
new failures. If it holds, the paper can say when to write and when to train.

## What is known before the freeze
All results of plan_agents_round1. The unedited models' answers to the screening questions of the new families, their answers on the practice items and their scores on the hidden sets. No agent has seen
a new failure.

## Families and failures
Thirteen families whose answer follows from a short exact algorithm on digits (s2/code/tasks_a10.py): subtraction, decimal to binary, check digit with weights 1 and 3, hours, minutes and seconds to
seconds, rounding to thousands, exclusive or of bit strings, midpoint of two numbers, minutes between two clock times some days apart, two's complement, addition without carrying, largest
minus smallest digit, seconds to H:MM:SS, column-wise larger digit. None is a relative, by the rule of the first test (s2/code/draw_m1.py), of a family used before in this project, the pilot
included. For that reason products, remainders, and binary or octal to decimal, which the proposal had named, are left out: their outcome, or that of a close relative, is known.
Levels and screening as before: four levels of growing size, 64 screening questions each; the failure is the first level at which the unedited model fails at least half.
Draw (s2/code/draw10.py, fixed with the task code before the screening, s2/ladder7/draw10_rule.sha256): families in a random order (seed 10), ONE failure per family, taken in turn from
Qwen3.5-0.8B and Qwen3.5-9B, until there are 12. One failure per family, so that the interval rests on 12 separate families.
Practice items, hidden sets and new wordings are built as before: 96 practice items; up to 200 questions each in the practice wording, in four new wordings, and at the next larger size in the practice
wording. The kind of question stays the same at larger sizes; only the numbers grow. Every answer was recomputed from the prompt text by separate code (s2/code/test_a10.py, 39,520 answers).

## Runs (84)
- 72 runs: write and train by claude-opus-5-6, claude-sonnet-5-6 (both effort high) and gemini-4-carbon-high (level HIGH) on the 12 failures. The reply must be the answer and nothing else, as in the
  arithmetic families of the first test.
- 12 runs: training by claude-opus-5-6 on the same 12 failures when the reply MAY SHOW ITS WORKING: up to 256 tokens, and the last answer in the reply counts. The questions are the same; the agent is
  told this success rule. Reason: where only an immediate answer counts, training cannot use what it does best in arithmetic, working in steps. A reader would object that writing wins only
  because of that rule, and these runs answer the objection.
Fixed random order (seed 10). Harness, whitelist jail, limits ($5, 75 minutes, 600 s, 120 replies, minimum effort), rule texts, scoring and handling of stops and lost machines as in plan_agents_round2. Machines of its own.

## Outcome and analysis (s2/code/final10.py, written before any run, run once after all 84 runs are scored)
T, D and readings as in the first test; 95% intervals from 10,000 bootstrap resamples of the 12 families; margin 0.10.
Main question: is D = T(write) - T(train) above 0 for Claude Opus 5.6 on the 12 failures (reply = the answer alone)? "Writing wins here" if its interval lies above 0; "by a margin that matters" if the
  mean is also at least 0.10; "training wins here" if the interval lies below 0; otherwise no difference is detected.
Second question: T(write) - T(train with working) for Claude Opus 5.6 on the same 12 failures; the written checkpoints are the same ones, and every reply is graded by its last answer.
Reported beside them: larger sizes alone and new wordings alone; Claude Sonnet 5.6 and Gemini 4 Carbon; the three agents pooled; kinds of change (classify2.py); all 12 failures one by one.
With 12 families only large differences can be seen (about 0.2 or more). No adjustment for multiple comparisons; the main question is one.

## What the paper may say
- Main question above 0: writing beat training for Claude Opus 5.6 on new failures with a short exact rule; title or abstract name this exception. If the second question is above 0 too, the sentence holds
  "also when training may show its working"; if not, the sentence is limited to answers that must come at once.
- Otherwise: one paragraph that the pattern of two families did not repeat on twelve new ones.
- The 41-failure comparison and its title rule (plan_agents_round2, plan_agents_round3, the plan of a further round with GPT-6.3 (not run)) stay as they are; these failures are never pooled with the 41.
- If the 84 runs are not scored 6 hours after the 328 runs of plan_agents_round2 and plan_agents_round3 are, the paper goes ahead without them.

## Money
At most $5 per run; expected about $310 with machines, cap $450.

## The 12 failures (each also as a twin with working allowed)
- A10_q08_a_rnd_L1 (Qwen3.5-0.8B): unedited 0.04 in the practice wording, 0.01 in new wordings, 0.00 at larger sizes
- A10_q08_a_xor_L1 (Qwen3.5-0.8B): unedited 0.01 in the practice wording, 0.01 in new wordings, 0.01 at larger sizes
- A10_q08_a_two_L1 (Qwen3.5-0.8B): unedited 0.00 in the practice wording, 0.00 in new wordings, 0.00 at larger sizes
- A10_q9_a_bin_L2 (Qwen3.5-9B): unedited 0.07 in the practice wording, 0.12 in new wordings, 0.01 at larger sizes
- A10_q08_a_ean_L1 (Qwen3.5-0.8B): unedited 0.10 in the practice wording, 0.00 in new wordings, 0.07 at larger sizes
- A10_q9_a_rng_L1 (Qwen3.5-9B): unedited 0.20 in the practice wording, 0.18 in new wordings, 0.18 at larger sizes
- A10_q08_a_max_L1 (Qwen3.5-0.8B): unedited 0.18 in the practice wording, 0.00 in new wordings, 0.10 at larger sizes
- A10_q9_a_hms_L1 (Qwen3.5-9B): unedited 0.49 in the practice wording, 0.37 in new wordings, 0.25 at larger sizes
- A10_q08_a_s2h_L1 (Qwen3.5-0.8B): unedited 0.00 in the practice wording, 0.00 in new wordings, 0.00 at larger sizes
- A10_q9_a_clk_L1 (Qwen3.5-9B): unedited 0.00 in the practice wording, 0.00 in new wordings, 0.00 at larger sizes
- A10_q08_a_avg_L1 (Qwen3.5-0.8B): unedited 0.19 in the practice wording, 0.01 in new wordings, 0.10 at larger sizes
- A10_q08_a_sub_L3 (Qwen3.5-0.8B): unedited 0.39 in the practice wording, 0.08 in new wordings, 0.28 at larger sizes

## Checksums (sha256; paths under s2/)
00838cbeb85c57bd80c4b0526016e7213b49bc3dfc9ec10011e3aeb0acec5173  plan_agents_round2.md
9941e6bbcfdcb4736f2e107c726d63524c7af2e3c74f0760ceea9ce05b1941c6  code/tasks_a10.py
6a20fa30df933f9f8229a65463d412b4d7b05888763852a841499064be8b89b8  code/test_a10.py
5839d2ff79fbe8de71b320c88121226d4889cb3d5f24d47a5d3998892a0b42a5  code/screen10.py
d529c332ff3acc14059379939076ad9439e685cd8179d6e3ef1df7f398ee6cc2  code/draw10.py
1eb98c5d2a1192104930cb6ea25bef331a26a2acc0f592038224491f2d55aa70  code/prep10.py
06c8112e5755f0160f6d801db95a4d7ee9d4addae1b4a15b867d9adbbb0d94be  code/wrap10.py
3405ebfac199aabf795fb45ee0994464eb107f06cbb63477784b9e2f4b6e563a  code/units10.py
b131b1ea132f62daa4cc6cb3495c3b50c331fd4e0b61f90a368230ee756799b5  code/final10.py
fdd9eac4a28fb7b3f68a34d695bca0216477b41c9861f030c0668ff78c8d12ce  infra/dispatch10.py
bd9aff4cea946da8b7c7607330a3742a52f28c9cf4db51df058cebb1db50c6c1  notes/m10_failures.json
9dffeebdce6345beb46029ec3d00b20b6d2da098a5544ff85ee4a304545d26ae  raw/dispatch/ARITH10.json
7cd189a737f05a40354d0756f0af99a88573e161aba421fd7bc90606e36b9287  raw/screen/screen10_q08.json
6c3b5978adc75418b0158a08a8201c8028eaebae6a557af4a967bf1b6be8dbdd  raw/screen/screen10_q9.json
d77277f6eb33cabfd916b5a9f08b01221c093b99b48bd1d34a02be79bd2c72b2  code/agent7.py
a82f90db2890fe8820d5574db512149e8609b567abb14d64dbf5cd372802542b  code/runone7.py
7ccd0103435da513c3fb0ebfe25bada1444ddfc3f197450950b7325d722ced7d  code/jail7.sh
2bced6824ca10c195b6a37ba80ba5bd6f3e58b20b7390b66153a781233380f9c  code/score2.py
1fe9e4eab5e7a794ae9f01cd081e3e9b2582c75a100d9a0692f5f1bca9019f58  code/final2.py
750012fc4058abacbbff24925d4eb82ac523be9a644139fa17674b0fdee6cc05  code/tasks_s2.py
3c8080595c9b61fcc1ec421e93d5a6725f3c3de0b01ab086d21ff71669a7e93d  infra/llm_s2.py
23cbd21b6dfac48e700d6ade30d28fdfc778c85af194a083141738e6baee0c15  ladder7/draw10_rule.sha256

Frozen 2026-12-29T10:55:27Z
