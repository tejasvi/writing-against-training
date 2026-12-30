#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""T, D, repairs and empty runs, for every agent in a folder of scored runs. Standard library only.

usage: python measures.py CASES [--runs RUNS]

CASES holds the cases (base.json and sense_base.json in every folder), RUNS the runs in folders CASE/RULE_AGENT, as
run_agent.py makes them. Without --runs the runs are taken from CASES, as in the data set of the paper.

T of a run: the mean of its accuracy in new wordings and with larger inputs, or the first alone where a case has no larger
inputs. A run without a checkpoint counts with the unedited target.
D: T(write) - T(train), for one agent on one case. A negative D means that training was ahead.
Repaired: at least half of the unedited target's failures on T are gone, and at most 5 points are lost on the 600 questions
about other skills.
"""
import argparse
import math
import os
import random

from cases import load_json
from tasks import FAMILIES, SETS

# Related families count as one in the bootstrap.
RELATED = {"kn_mmlu": "exam_questions", "kn_pro": "exam_questions", "rs_gsm": "math_problems", "rs_math": "math_problems",
           "cut_gsm": "math_problems"}
MARGIN = 0.10  # a difference that matters to a user


class Missing(Exception):
    pass


def mean(values):
    return sum(values) / len(values)


def accuracies(marks, family, sense, arm, judged):
    """Accuracy in each hidden set. In families with a judge an answer counts only if the judge said yes."""
    out = {}
    for which in SETS:
        if which not in marks:
            continue
        right = marks[which]["ok"]
        if judged and FAMILIES[family].judged:
            if sense is None or (arm not in sense["sense"] and sum(right)):
                raise Missing("the judge has not read the answers (judge.py)")
            votes = sense["sense"].get(arm, {}).get(which, {})
            right = [ok * int(votes.get(str(i), 0)) for i, ok in enumerate(right)]
        out[which] = mean(right)
    return out


def measure_t(accuracy):
    return (accuracy["nw"] + accuracy["lg"]) / 2 if "lg" in accuracy else accuracy["nw"]


def read_run(case_folder, run_folder, judged=True):
    base, arms = load_json(f"{case_folder}/base.json"), load_json(f"{run_folder}/arms.json")
    result = load_json(f"{run_folder}/result.json")
    if arms is None or result is None:
        raise Missing("not scored (score.py)")
    if result["status"].startswith("error"):
        raise Missing(f"ended with an {result['status'][:60]}")
    family = base["fam"]
    before = accuracies(base["nothing"], family, load_json(f"{case_folder}/sense_base.json"), "nothing", judged)
    after, guard = before, base["nothing"].get("guard", {}).get("acc")
    loss = 0.0
    if arms["edited"]:
        after = accuracies(arms["edit"], family, load_json(f"{run_folder}/sense_arms.json"), "edit", judged)
        loss = guard - arms["edit"]["guard"]["acc"] if guard is not None and "guard" in arms["edit"] else None
    t0, t = measure_t(before), measure_t(after)
    return dict(
        family=family, unedited=t0, T=t, accuracy=after, loss=loss,
        repaired=None if loss is None else t - t0 >= 0.5 * (1 - t0) - 1e-9 and loss <= 0.05 + 1e-9,
        empty=not arms["edited"] or arms["stats"]["changed"] == 0, dollars=result["usd_llm"] + result["usd_gpu"])


def percentile(ordered, share):
    place = share * (len(ordered) - 1)
    low = math.floor(place)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (place - low) * (ordered[high] - ordered[low])


def interval(differences, draws=10000):
    """95% percentile interval: whole families are drawn again, with replacement. differences: [(family, D)]."""
    groups = {}
    for family, d in differences:
        groups.setdefault(RELATED.get(family, family), []).append(d)
    names, r, means = sorted(groups), random.Random(0), []
    for _ in range(draws):
        drawn = [groups[r.choice(names)] for _ in names]
        means.append(sum(map(sum, drawn)) / sum(map(len, drawn)))
    means.sort()
    return percentile(means, 0.025), percentile(means, 0.975), len(names)


def verdict(d, low, high):
    if low > 0 or high < 0:
        better = "writing was better" if d > 0 else "training was better"
        return better + (", by a margin that matters" if abs(d) >= MARGIN else "")
    if low > -MARGIN and high < MARGIN:
        return "the rules are within 10 points"
    return "undecided"


def find_runs(cases, runs, start="", without=()):
    """{agent: {case: {rule: run folder}}} for the rules write and train."""
    found = {}
    for case in sorted(os.listdir(cases)):
        if not case.startswith(start) or not os.path.isdir(f"{runs}/{case}"):
            continue
        base = load_json(f"{cases}/{case}/base.json")
        if base is None or base["fam"] in without:
            continue
        for name in sorted(os.listdir(f"{runs}/{case}")):
            rule, _, agent = name.partition("_")
            if rule in ("write", "train") and os.path.isdir(f"{runs}/{case}/{name}"):
                found.setdefault(agent, {}).setdefault(case, {})[rule] = f"{runs}/{case}/{name}"
    return found


def one_decimal(share):
    """A share in percent with one decimal, halves away from zero."""
    return math.copysign(math.floor(abs(share) * 1000 + 0.5 + 1e-7) / 10, share)


def describe(case, rule, agent, run):
    names = dict(id="practice wording", nw="new wordings", lg="larger inputs")
    shown = ", ".join(f"{names[k]} {one_decimal(v):.1f}%" for k, v in run["accuracy"].items())
    end = "; empty run" if run["empty"] else ""
    if run["repaired"] is not None:
        end += "; repaired" if run["repaired"] else "; not repaired"
    return f"{case} {rule}_{agent}: T {one_decimal(run['T']):.1f}% (unedited {one_decimal(run['unedited']):.1f}%); {shown}{end}"


def report(agent, pairs):
    """Print the measures of one agent. pairs: a list of (WRITE run, TRAIN run), one for each case."""
    write, train = zip(*pairs)

    def average(runs, key):
        return mean([run[key] for run in runs])

    def count(runs, key):
        return "not known" if any(run[key] is None for run in runs) else sum(run[key] for run in runs)

    print(f"\n{agent}: {len(pairs)} case{'' if len(pairs) == 1 else 's'}")
    unedited, t_write, t_train = (one_decimal(average(*x)) for x in ((write, "unedited"), (write, "T"), (train, "T")))
    print(f"  T            unedited {unedited:.1f}%   write {t_write:.1f}%   train {t_train:.1f}%")
    differences = [(w["family"], w["T"] - t["T"]) for w, t in pairs]
    d = mean([difference for _, difference in differences])
    low, high, families = interval(differences)
    if families >= 5:
        end = f", 95% interval [{one_decimal(low):+.1f}, {one_decimal(high):+.1f}], {families} families: {verdict(d, low, high)}"
    else:
        end = " (no interval: it needs at least five families)"
    print(f"  D            {one_decimal(d):+.1f} points{end}")
    print(f"  repaired     write {count(write, 'repaired')}   train {count(train, 'repaired')}")
    print(f"  empty runs   write {count(write, 'empty')}   train {count(train, 'empty')}")
    print(f"  dollars/run  write {average(write, 'dollars'):.2f}   train {average(train, 'dollars'):.2f}")


def main():
    parser = argparse.ArgumentParser(description="T, D, repairs and empty runs of all agents in a folder.")
    parser.add_argument("cases", help="folder with the cases, for example files of the data set")
    parser.add_argument("--runs", help="folder with the runs (default: the folder of the cases)")
    parser.add_argument("--agents", nargs="+", help="only these agents")
    parser.add_argument("--only", default="", metavar="START", help="only cases whose name starts with this, like M1_")
    parser.add_argument("--without", nargs="+", default=[], metavar="FAMILY", help="leave out these families")
    parser.add_argument("--no-judge", action="store_true", help="count free text without the judge")
    parser.add_argument("--each", action="store_true", help="also print every run")
    x = parser.parse_args()
    missing, alone = [], []
    found = find_runs(x.cases, x.runs or x.cases, x.only, x.without)
    if not found:
        parser.exit(1, f"no runs found in {x.runs or x.cases}\n")
    for agent, cases in found.items():
        if x.agents and agent not in x.agents:
            continue
        pairs = []
        for case, folders in cases.items():
            read = {}
            for rule, folder in folders.items():
                try:
                    read[rule] = read_run(f"{x.cases}/{case}", folder, judged=not x.no_judge)
                except Missing as reason:
                    missing.append(f"{folder}: {reason}")
            if len(read) == 2:
                pairs.append((read["write"], read["train"]))
            lines = [describe(case, rule, agent, run) for rule, run in read.items()]
            if x.each and lines:
                print("\n".join(lines))
            elif len(read) == 1:
                alone += lines
        if pairs:
            report(agent, pairs)
    if alone:
        print("\nWithout a partner under the other rule, so without D:\n  " + "\n  ".join(alone))
    if missing:
        print("\nLeft out:\n  " + "\n  ".join(missing))


if __name__ == "__main__":
    main()
