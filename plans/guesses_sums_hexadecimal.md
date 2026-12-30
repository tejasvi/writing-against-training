<!-- Guesses written down before the results were read. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# A guess written down before the scores: does writing win on exact arithmetic?
Proposed by a separate AI agent (2026-12-29T10:02Z). Written while the 328 runs of plan_agents_round2 and plan_agents_round3 were going on. No score, accuracy or answer of any of these
runs had been read by the AI agent that wrote this file: only statuses, costs, times, stop reasons and whether a checkpoint was saved (s2/ladder7/health7.py and endings.py print nothing else).

## Where the guess comes from (known results of the five earlier agent settings)
Mean D = T(write) - T(train) per family (paper, Table 3): on hexadecimal, Claude Opus 5.6 +0.60, against -0.23 (Haiku 5.5), -0.34 (Sonnet 5.5), -0.24 (3.8 Flash), -0.69 (Carbon at medium); on sums
Claude Opus 5.6 +0.38, against -0.33, -0.41, -0.61 and -0.76. These are the only two of 20 family clusters in which any agent's writing was ahead by 10 points or more. At larger sizes on
hexadecimal the written checkpoints of Opus scored 1.00, 1.00 and 0.995, the runs with gradients between 0.00 and 0.945 (read from the raw files by the AI agent that proposed the test).

## The guess
Failures: M1_q08_ar_hex_L1, M1_q9_ar_hex_L3, M1_q08_ar_sum_L1, M1_q9_ar_sum_L3 (two families). New agent settings: Claude Sonnet 5.6, Gemini 4 Carbon at high, Gemini 4 Neon, Gemini Helium.
G1 (the proposed guess): on these four failures writing scores above training: the mean of D over the four failures is above 0 for each of the four new settings.
G2 (a narrower guess, put beside it): that happens only for an agent that writes the algorithm as an exact circuit, so the mean of D over the four failures is above 0 for Claude Sonnet 5.6 and for
Gemini 4 Carbon at high, and at or below 0 for Gemini 4 Neon and Gemini Helium.
G3: on the larger sizes alone (set lg), whenever a new agent hands in a hand-designed circuit (kind "circuit" of classify2.py) on one of the four failures, it scores at least as high there as the
same agent's training.

## How it will be read
After ladder7.py and ladder8.py have been run: the four values of D per setting, their mean, and the accuracies on lg, as a table (s2/code/arith_guess.py). Four failures from two families decide nothing:
this is a prediction that can be wrong, not a test, and it gets no interval. The test is plan_digits_test, on new failures.

Written down 2026-12-29T10:04:10Z
