<!-- Copy of a plan that was fixed before the runs it describes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# plan_budget_probe: the budget probe (exploratory, small; written before any probe run)
Question (from a note of a separate AI agent, 21:08Z): in M1, 18 of Gemini 4 Carbon's 43 writing runs handed in no changed model: 11 used up the $5 without ever saving a
checkpoint, 6 ended with a diagnosis but no change, 1 was stopped by a safety filter. Is its writing deficit a matter of money and time?

Runs: gemini-4-carbon, rule write, with every limit doubled ($10 in tokens and GPU time, 150 minutes, 240 replies; 600 s per call and the minimum effort
unchanged), label writeX2, on the 9 failures where its M1 writing run ended "budget used up" with no checkpoint, n_spf left out (safety stops of the other
agent): M1_q08_ar_hex_L1, M1_q08_kn_pop_L1, M1_q08_loop_repeat_L1, M1_q08_n_caesar_L1, M1_q08_n_dyck_L1, M1_q08_n_morse_L1, M1_q08_rs_codeout_L1,
M1_q9_ar_sum_L3, M1_q9_rs_codeout_L1 (list in s2/notes/probe6_failures.json). Harness, rules text, hidden sets, scoring and judge as in M1
(s2/code/runone6.py = runone2.py plus this label; s2/infra/dispatch6.py = dispatch2.py plus this label and the check of this file).

Outcome (s2/code/probe6.py, once after the 9 runs): T and the number of runs with a changed model; T(write, doubled) - T(train, $5) and
T(write, doubled) - T(write, $5) on the same failures, family bootstrap as in M1. Selection: these failures were chosen BECAUSE the $5 writing run failed,
so any gain over the $5 run partly reflects luck between runs (two runs of the same cell differ by 0.059 on average in M1); the comparison with training
on the same failures is the more useful one. Reading, stated now: if the doubled runs reach the training score within 10 points, writing's deficit there is
a cost difference ("writing needs more money"); if they stay far below, it is not money. No claim beyond these 9 failures and this agent.
Money: at most 9 x $10 + 2 boxes for about 5 hours, about $120 all-in.
