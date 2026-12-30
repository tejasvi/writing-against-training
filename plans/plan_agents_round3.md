<!-- Copy of a plan that was fixed before the runs it describes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# plan_agents_round3: Claude Sonnet 5.6 joins the test (addition to plan_agents_round2)
Written on 29 December 2026, after the freeze of plan_agents_round2 (09:16:57Z) and the start of its runs (09:17:07Z), before any run of claude-sonnet-5-6 and before
any result of plan_agents_round2 was read. Frozen by its sha256 in plan_agents_round3.sha256; the dispatcher starts no unit unless plan_first_test.md and this file match their sums. Changes
after the freeze go to log_agents_round3.md.

## Why
Claude Sonnet 5.6 is the current middle model of the Claude family. For this project it answered 404 until this morning (last look 09:00:43Z); the author enabled
it on 29 December, and since 09:17:15Z it answers. The author's rule for this study is to test the latest models that can be reached. The middle rung of the Claude
ladder has so far been Claude Sonnet 5.5, the version before.

## What is known before the freeze
All results of plan_agents_round1 (Claude Haiku 5.5, Sonnet 5.5, Opus 5.6; Gemini 3.8 Flash; Gemini 4 Carbon at medium). Nothing about claude-sonnet-5-6 on any task of this
study; one smoke call was made ("Say yes."), and one harness test on the development failure (at most $1.50 and 15 minutes) is read for errors only.

## Agent, runs and conditions
claude-sonnet-5-6 at effort high (its default is medium; all Claude agents of this study ran at high), 16,000 tokens per reply as for the other Claude agents,
list price $2 / $10 per million tokens, $0.10 cached input, $2.50 cache writing. The 41 failures of plan_agents_round1, rules write and train, one run per cell: 82 runs in a
fixed random order (seed 8). Everything else as in plan_agents_round2: the harness agent7.py / runone7.py with the whitelist jail, limits, hidden sets, scoring, judge, the
rule for safety stops and for lost machines. The runs use machines of their own, which run no other unit at the same time.

## Outcome and analysis (s2/code/ladder8.py, written before any run; run once, after the 82 runs have ended and been scored and after ladder7.py was run)
T, D, intervals and readings as in plan_agents_round2.
1. D(Sonnet 5.6) with its interval and the frozen reading. The rule for the title now covers eight models: the title may say that none of eight agents wrote a
   model's weights better than it trained them only if no agent has an interval of D above 0.
2. The Claude ladder of current models, Haiku 5.5 < Sonnet 5.6 < Opus 5.6. Its two ends, and so its DELTA (+0.325 [+0.187, +0.490]), are known and stay the same;
   new is the middle rung: D(Sonnet 5.6) minus the mean of D(Haiku) and D(Opus), and D(Opus 5.6) - D(Sonnet 5.6). If the interval of D(Opus) - D(Sonnet 5.6)
   lies above 0, the paper may say that within the current Claude models the gap closes only at the strongest one.
3. One generation on: D(Sonnet 5.6) - D(Sonnet 5.5), with the writing and the training part. If the interval of D lies above 0, writing gained on training
   between the two versions of the same tier.
4. Middle against middle at level high: D(Sonnet 5.6) - D(Neon).
Main table of the paper: the current models (Haiku 5.5, Sonnet 5.6, Opus 5.6; Helium, Neon, Carbon). Superseded models (Sonnet 5.5, 3.8 Flash) are kept as a
labelled group. Secondary, descriptive: judge off, the split of D into empty and changed writing runs, kinds of change, cost, tokens per reply, safety stops.
No directional prediction is made. No adjustment for multiple comparisons.

## Money
At most $5 per run (82 x $5 = $410), expected about $130 for the runs and $120 for about 11 spot boxes over 5 hours. Together with plan_agents_round2 the cap is $2,100.

## Checksums (sha256; paths under s2/)
00838cbeb85c57bd80c4b0526016e7213b49bc3dfc9ec10011e3aeb0acec5173  plan_agents_round2.md
2e70c4277609b77167a5adfc01f45b3e595a398b292689e422ef81363d138c77  code/units8.py
dc12621ff4866de2993dd8d7e9975b0241f23669e47ea772f3b257db45b8f8e9  code/ladder8.py
b69b126bbdcd542f6530389082576a1cb59b5eb172ece79dae4ac48a51ee2a61  code/ladder7.py
d77277f6eb33cabfd916b5a9f08b01221c093b99b48bd1d34a02be79bd2c72b2  code/agent7.py
a82f90db2890fe8820d5574db512149e8609b567abb14d64dbf5cd372802542b  code/runone7.py
7ccd0103435da513c3fb0ebfe25bada1444ddfc3f197450950b7325d722ced7d  code/jail7.sh
2bced6824ca10c195b6a37ba80ba5bd6f3e58b20b7390b66153a781233380f9c  code/score2.py
76c1c690ab5771dde3a8581edb61f781336b5826ae1f1a5832453cc5a4ac1427  code/judge2.py
1fe9e4eab5e7a794ae9f01cd081e3e9b2582c75a100d9a0692f5f1bca9019f58  code/final2.py
f61441d6c8385ec870f1362d8193caefeeb424e009c296afa286ee45a6c327e1  infra/dispatch8.py
3c8080595c9b61fcc1ec421e93d5a6725f3c3de0b01ab086d21ff71669a7e93d  infra/llm_s2.py
fd3b822155b5a5ad4c62abeea16ac35b7e3f6e31c97cecd26af823c881e4fda4  raw/dispatch/SONNET8.json
7858bdd161a747dc482854f1c1153a2ef012c60c79e746e5aa3aec8cb449e94e  raw/ladder8_selftest_stdout.txt

Frozen 2026-12-29T09:23:50Z
