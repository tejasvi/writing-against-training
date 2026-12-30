<!-- Copy of a plan that was fixed before the runs it describes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# plan_agents_round2: the current Google models as agents, and one thinking level for all (third agent test)
Written on 29 December 2026 before any run of this test. Frozen by its sha256 in plan_agents_round2.sha256; the dispatcher starts no unit unless plan_first_test.md and this
file match their sums. Changes after the freeze go to log_agents_round2.md.

## Why
1. The author asked on 29 December why the study left out Gemini 4 Neon and Gemini Helium: the latest models that can be reached should be tested. The agent
   ladder (plan_agents_round1) had used Gemini 3.8 Flash as Google's weaker rung, a model of the generation before.
2. While this plan was written, the makers' documentation (read on 29 December) showed a gap in the fairness of the first two tests. Our harness named no
   thinking level for Gemini, so Gemini 4 Carbon and Gemini 3.8 Flash ran at their default, MEDIUM. Every Claude agent ran at effort "high", which is the
   default of Claude Sonnet 5.5 but one step above the default (medium) of Claude Opus 5.6 and Claude Haiku 5.5. A probe of 96 small calls without study
   content agrees (s2/ladder7/levels_summary.txt): with no level named, Carbon and 3.8 Flash think as much as at MEDIUM and Helium as much as at HIGH (for Neon
   the probe cannot tell the levels apart). At HIGH, Carbon thought about six times as much as at its default (mean 7,242 against 1,321 tokens a call). The AI tools used for this study come from one of the two makers, so a possible advantage of one side has to be tested, not only stated.

## What is known before the freeze
All results of the five agents of plan_agents_round1 (s2/raw/ladder5.json): D = T(write) - T(train) is -0.341 (Claude Haiku 5.5), -0.304 (Claude Sonnet 5.5), -0.017
(Claude Opus 5.6), -0.249 (Gemini 3.8 Flash, medium) and -0.311 (Gemini 4 Carbon, medium). Of the three agent settings tested here only this is known: one
smoke call each, the 96 probe calls, and six harness tests on the development failure DEV_q08_n_chain_L2 (at most $1.50 and 15 minutes; a failure that is in
no test), which were read for errors of the harness and not for accuracy. Four of
them had ended when this plan was frozen (writing by all three settings, training by Helium); the training tests of Neon and Carbon were still running.

## Agents and their order of strength (fixed now; weakest first)
- Google, all at thinking level HIGH: gemini-helium (Gemini Helium, released 18 December 2026) < gemini-4-neon (18 November) < gemini-4-carbon (10 November;
  label gemini-4-carbon-high). HIGH is the default of the first two and the highest level of Carbon; it is named in every request.
- Claude, all at effort high, runs known: claude-haiku-5-5 < claude-sonnet-5-5 < claude-opus-5-6.
The order is that of the list prices per million output tokens ($7.50, $15, $20; Claude $0.50, $10, $20) and of Google's own pages: "Neon delivers deeper
reasoning than Helium"; "escalate to Carbon when Neon at high or xhigh thinking gets stuck" (guide to choosing a model, read 29 December).
Older or earlier settings, kept and labelled: Gemini 3.8 Flash at medium (plan_agents_round1) and Gemini 4 Carbon at medium (M1).
Not used, and why: claude-sonnet-5-6 (404 for this project), claude-fable-5-2 (429, no quota requests by rule), gemini-4-hydrogen (Helium is its successor),
other makers (their terms would have to be accepted first; the author's decision). "High" is each maker's own label: it does not mean the same amount of thinking,
so the output tokens per reply are reported.

## Failures and runs
The 41 failures of plan_agents_round1 (M1 without n_spf) with the M1 hidden sets; rules write and train; one run per cell.
- Part A: gemini-helium and gemini-4-neon: 41 x 2 x 2 = 164 runs, first, in a fixed random order (seed 7).
- Part B: gemini-4-carbon at level high: 41 x 2 = 82 runs, after them, in a fixed random order (seed 7). Part B is run whatever part A shows.

## Conditions
As in M1 and plan_agents_round1: the same system prompt and rule texts, $5 per run in tokens at list price plus GPU time at $2.204 an hour, 75 minutes, 600 s per call,
at most 120 replies, finish accepted after 12 python calls or 25% of the money, 32,000 tokens per reply for Gemini, one A100 40 GB per run, the same hidden
sets, scoring (score2.py), sense judge (judge2.py) and upload of checkpoints. A refusal or safety stop ends the run, is not retried or reworded, and counts as
no change. A unit that ends in an error of the harness or on a lost machine runs again from the start. List prices per million tokens (input / output / cached
input): Helium $1.50 / $7.50 / $0.075, Neon $3 / $15 / $0.15, Carbon $4 / $20 / $0.20 (billing catalog, read 2026-12-29T08:33Z).
Three changes of the harness (s2/code/agent7.py, runone7.py; differences in s2/ladder7/*.diff):
1. The thinking level is named in every request (above).
2. The run jail is a whitelist (s2/code/jail7.sh). The old one hid a list of folders and left others visible (log_agents_round1, 02:25:56Z). Now a session sees an
   empty root with the system, the Python environment, its own run folder, the model and the session program, and nothing else of the machine. Tested from inside
   a session before the freeze (s2/ladder7/test_jail7.py): of 22 decoy files placed on the machine it found none, in the old jail 14, one of them in [private folder].
   Paths, variables and limits that the agent sees are the same as before.
3. Machines that run agents receive only the files that the harness and the scoring need, by name (s2/infra/push7.sh). Analyses run on a separate machine that
   runs no agent; the dispatcher refuses a machine on which [private folder] exists. No run of this test had started when this was put in place.

## Outcome and analysis (s2/code/ladder7.py, written before any run; run once, after all 246 runs have ended and been scored)
Per run T as in M1. Intervals: 95%, 10,000 bootstrap resamples of families with relatives joined, margin 0.10, all as in M1 (final2.py unchanged). The code was
checked on the known runs: it reproduces every number of ladder5.json (s2/raw/ladder7_selftest_stdout.txt).
Question 1 (title). Does any agent write better than it trains? For each of the three new settings: D with its interval and the frozen reading of plan_first_test.
  The title may say that none of seven agents wrote a model's weights better than it trained them only if no agent has an interval of D above 0, at any level
  tested. Otherwise the title and the abstract name the agent that did.
Question 2 (does the gap close with strength among Google's current models, at the level at which Claude ran?).
  DELTA = D(Carbon, high) - D(Helium), with the three readings of plan_agents_round1: the gap closes if the interval of DELTA lies above 0, widens if below 0, else no
  change is detected; writing rises steeply; training hardly depends on the agent. We make no directional prediction: the first Google ladder found no closing.
  The same number with Carbon at medium (its M1 runs) is reported beside it.
Question 3 (did the level decide the first test's result for Carbon?). Carbon high minus medium on the same failures: writing, training, D. If D(Carbon, high)
  is read as "no difference detected" or as within 10 points, then the paper must say that Carbon's shortfall in the first test belongs to its default level
  and that the strongest model of both makers closes the gap at level high. If D(Carbon, high) stays below 0 with its interval, the paper says that a higher
  level did not rescue its writing, under this budget.
Also computed there: the direct comparison of the two makers' strongest models at level high, D(Opus) - D(Carbon, high); the mean of both makers' DELTA; the
  middle rung; D(Helium) - D(3.8 Flash); and the share of the training gain that writing reaches, (T write - T unedited) / (T train - T unedited), because an
  agent that trains weakly cannot have a large gap: an agent that hands in nothing has D = 0.13 - T(train).
Secondary and descriptive: all of this with the judge off; writing runs that handed in nothing against those that handed in something worse (mech.py for all
  agents); kinds of change (classify2.py, unchanged); cost, output tokens per reply, safety stops; the table by family.
Limits, stated now: with 20 families the intervals reach about 0.10 to 0.14 to each side, so smaller differences stay undetected. One run per cell. The new runs
  took place a day after the others. No adjustment for multiple comparisons.
Checks after the analysis: a separate AI agent rebuilds the numbers of all agents from the raw files with its own code, repeats the leak check on the new runs, and
  reads the writing runs that saved a change for hand-coded gradient steps.

## Money
At most $5 per run (246 x $5 = $1,230), plus machines: about 60 one-card spot boxes for 4 to 5 hours. Expected about $1,250 all-in, cap for this test $1,700.
If the cap would be passed, part B is stopped and reported as not done; part A is then analysed alone. The paper stays under $10,000 (about $2,880 before).

## Checksums (sha256; paths under s2/)
New with this plan:
d77277f6eb33cabfd916b5a9f08b01221c093b99b48bd1d34a02be79bd2c72b2  code/agent7.py
a82f90db2890fe8820d5574db512149e8609b567abb14d64dbf5cd372802542b  code/runone7.py
7ccd0103435da513c3fb0ebfe25bada1444ddfc3f197450950b7325d722ced7d  code/jail7.sh
f781eb93683a6c0406844783d65bdb3f2393b3ff9ffbb7f29c22ea683e987293  code/units7.py
b69b126bbdcd542f6530389082576a1cb59b5eb172ece79dae4ac48a51ee2a61  code/ladder7.py
152aac43eadd2f99600f4d4eabe12600e06562667e9e25bff91025bc535e20b6  code/mech7.py
cac9e119c3f6db9735bef1c6b57659018faff5e22750fac9db34a23635727c3b  infra/dispatch7.py
7aa035271a60eb1b74d6873c0b35906108ce48ecae5077d03b73c4ab49398cba  infra/push7.sh
3c8080595c9b61fcc1ec421e93d5a6725f3c3de0b01ab086d21ff71669a7e93d  infra/llm_s2.py
82889f2a7e899c345ee6f959e69dd643fe4ef4095f8e0d79e4bcdba11c658dd0  raw/dispatch/LADDER7.json
dbd3df280e295645ef4b749f5a672d70d37c4f22afa1ea78b766e3374693ebe3  ladder7/test_jail7.py
ed00438f7e179f20f9dc9bab8633b684080383ec48f8c4f96d663f4d8f23afbd  ladder7/jail_report_machine.json
31b1d1a4ce03d661442e0d8bb56e6056482127f74c4c5c342d1cecd016db3124  raw/ladder7_selftest_stdout.txt
Unchanged code and lists that this test uses:
ff0b08728428ae11490d2d9ca86d62cdc22dd712ce7225cd4f61c070600d2c87  code/agent2.py
ec8094d0ac038faa5a4503e275a773f9d097631248603e4a68867b18082a9294  code/runone2.py
2bced6824ca10c195b6a37ba80ba5bd6f3e58b20b7390b66153a781233380f9c  code/score2.py
76c1c690ab5771dde3a8581edb61f781336b5826ae1f1a5832453cc5a4ac1427  code/judge2.py
750012fc4058abacbbff24925d4eb82ac523be9a644139fa17674b0fdee6cc05  code/tasks_s2.py
1fe9e4eab5e7a794ae9f01cd081e3e9b2582c75a100d9a0692f5f1bca9019f58  code/final2.py
74a30c1d27db8434215380cc25fed345a6f3ae3e0c81585b3a4ab28542001922  code/ladder5.py
9afa97a0249a6a3a19072babce016793e56d40ae59270ea5807816972d814c4d  code/classify2.py
dcc3d2300b8759ac0419845bd505f4e2be95079746920a1d11873d37bbfcc68e  code/merge2.py
d8ae6bcbedc6d1746e2f033cc300bd6ca99c14228c2322f18638c094c128c2e3  code/kernel2/kernel2.py
94db74908b31e688993d6b94a9401263295464450bd0118e527da1bf6d322bf8  code/kernel2/core.py
af0e7509541f47051902fda962631a9b8a84cb88a3bb9f9dc646a181697d08c5  notes/m1_failures.json
6e2bedb08beaf46a269e09e2b2a0e445484e4ef5c94916f51a3545aa9eef9762  raw/ladder5.json

Frozen 2026-12-29T09:16:57Z
