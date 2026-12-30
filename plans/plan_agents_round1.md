<!-- Copy of a plan that was fixed before the runs it describes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# plan_agents_round1: the agent ladder (stage two, extension under M4: "more runs only where an interval still decides something")
Written 2026-12-28 after the M1 main number (21:05Z) and before any ladder run. Frozen by its sha256 in plan_agents_round1.sha256; the dispatcher starts no ladder unit unless
both plan_first_test.md and this file match their sums. Changes after the freeze go to log_agents_round1.md.

## Why
M1 (plan_first_test) gave mean D = T(write) - T(train) = -0.160 [-0.233, -0.100] over two agents, but the two agents differ: with claude-opus-5-6 the rules are within
10 points (-0.016 [-0.098, +0.075]); with gemini-4-carbon writing loses by 0.305 [-0.431, -0.195]. Training scored about the same with both (0.666, 0.652).
A note of a separate AI agent (21:08Z) proposes the test that decides between "writing is a skill that rises with the agent" and "writing is maker-specific noise":
more agents of graded strength under both rules.

## Hypothesis (fixed now)
H5: the score of training hardly depends on the agent; the score of writing rises with the agent's strength, so the gap D shrinks as the agent gets stronger.

## Agents and their order of strength (fixed now; weakest first within each maker)
- Claude: claude-haiku-5-5 (new) < claude-sonnet-5-5 (new) < claude-opus-5-6 (M1 runs, reused).
- Google: gemini-3.8-flash (new) < gemini-4-carbon (M1 runs, reused).
The order is the maker's own tiering (small / middle / large model; Flash tier / newer generation), which is also the order of list price per output token:
Haiku 5.5 $0.50, Sonnet 5.5 $10, Opus 5.6 $20 per million; Gemini 3.8 Flash $7.50, Gemini 4 Carbon $20 per million. No agent's score on any task of this
project was seen before the order was fixed (the new agents had only one smoke call each: "use the python tool once to print 2+2").
Not used, and why: claude-sonnet-5-6 and claude-sonnet-5 (404 on this project), claude-fable-5-2 / -5-1 (quota exhausted, 429; no quota requests by rule),
third makers (xai grok-4.6 / 4.7: not enabled for us; enabling would accept new terms, which is the author's decision). Smoke calls 2026-12-28 21:12:52Z-21:15:56Z (ledger of box machine-c15, tag smoke5; the calls that failed are not in a ledger).

## Failures
All 43 failures of M1 except the two of family n_spf (M1_q08_n_spf_L1, M1_q9_n_spf_L2: three safety stops of Claude in M1): 41 failures, the M1 hidden sets.

## Conditions (identical to M1, plan_first_test)
Same harness (s2/code/agent2.py, runone2.py, kernel2, jail2.sh), the two rules write and train with the M1 texts, the same limits ($5 per run in tokens + GPU time
at $2.204/h, 75 minutes, 600 s per call, at most 120 replies, finish allowed only after 12 python calls or 25% of the money), one A100 per run, the same
hidden sets, scoring (score2.py run: edit and placebo (ii)), sense judge (judge2.py) and checkpoint upload. Claude agents: effort high, 16,000 tokens per reply
(as Opus in M1). Gemini 3.8 Flash: default thinking, 32,000 tokens per reply (as Carbon in M1). Prices: list prices in s2/infra/llm_s2.py (Haiku 5.5 at its
higher price for prompts above 100,000 tokens). A refusal or safety stop ends the run (no retry, no fallback model) and counts as a run without checkpoint.
Runs: 41 failures x 2 rules x 3 new agents = 246 units, in a fixed random order (seed 5), on one-card spot boxes; a unit that ends without a result
(machine lost) runs again, as in M1.

## Outcome and analysis (code s2/code/ladder5.py, written before any ladder run; sha256 below)
Outcome per run: T as in M1 (mean of accuracy on new wordings and on larger sizes, or new wordings alone; sense judge for the SENSE families).
Per maker, with the weakest agent w and the strongest s, per failure:
  writing gain = T_write(s) - T_write(w);  training gain = T_train(s) - T_train(w);  DELTA = D(s) - D(w) = writing gain - training gain.
Means over failures with 95% intervals from 10,000 bootstrap resamples of families (relatives joined as in M1), margin 0.10 as in M1.
Primary: DELTA for Claude (Haiku 5.5 -> Opus 5.6). Replication: DELTA for Google (Flash 3.8 -> Carbon 4). Joint: the mean of the two makers' DELTA per failure.
Reading per maker, stated now:
- "writing gains on training with strength" if the interval of DELTA lies above 0 ("loses ground" if below 0, else "no change detected");
- "writing rises steeply" if the interval of the writing gain lies above 0 and its mean is at least 0.10;
- "training hardly depends on the agent" if the interval of the training gain lies within -0.10 and +0.10.
H5 holds for a maker if all three readings hold. Secondary, descriptive: per-agent T, D, edited runs, cost, safety stops; the middle rung (Sonnet's D against the
straight line between Haiku and Opus); the same numbers with the judge switched off; kinds of edit by agent (classify2.py, unchanged). No extrapolation of a
"crossing point" beyond the strongest agent tested is claimed as a finding.
The ladder number is computed once, after every ladder unit has ended and been scored (ladder5.py without --partial); --partial is for watching the harness only.

## Money
At most $5 per run in tokens and GPU time as in M1 (246 x $5 = $1,230 at most, plus reruns of lost units), plus boxes (about 26-45 one-card spot boxes for
about 6 hours). Cap for the whole ladder: $2,000 all-in. Paper total stays under $10,000.

## Files fixed with this plan
- s2/code/units5.py writes s2/raw/dispatch/LADDER.json (the 246 units in their order, seed 5).
- s2/infra/dispatch5.py = dispatch2.py with one change: it also checks this file's sum.
- s2/code/ladder5.py (analysis). Sums of these three files are listed in plan_agents_round1.sha256 below the sum of this file.
