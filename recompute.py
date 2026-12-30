#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recomputes the main numbers of the paper from runs.jsonl and failures.jsonl.

usage: python3 recompute.py        (Python 3, standard library only, a few seconds)

T of a run is the mean of its accuracy in new wordings (nw) and with larger inputs (lg), or nw alone where a case has no
larger inputs. A run without a checkpoint counts with the T of the unedited target. The field T in runs.jsonl already
follows these rules, with the decisions of the judge. D = T(write) - T(train) for one agent and one case, in points.
Intervals: 10,000 bootstrap resamples of the task families, with related families counted as one. The paper used other
random numbers, so the ends of the intervals can differ by up to about one point.
"""
import collections
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
RELATED = {"kn_mmlu": "exam", "kn_pro": "exam", "rs_gsm": "word problems", "rs_math": "word problems", "cut_gsm": "word problems"}


def read(name):
    return [json.loads(line) for line in open(os.path.join(HERE, name), encoding="utf-8")]


def mean(v):
    return sum(v) / len(v)


def r1(x):
    """One decimal, halves away from zero, as in the paper."""
    return math.copysign(math.floor(abs(x) * 10 + 0.5 + 1e-7) / 10, x)


def interval(pairs, draws=10000):
    groups = collections.defaultdict(list)
    for family, d in pairs:
        groups[RELATED.get(family, family)].append(d)
    sums = [(sum(v), len(v)) for v in groups.values()]
    rng, out = random.Random(0), []
    for _ in range(draws):
        pick = rng.choices(sums, k=len(sums))
        out.append(sum(s for s, _ in pick) / sum(n for _, n in pick))
    out.sort()
    return out[int(0.025 * draws)], out[int(0.975 * draws) - 1]


def show(title, runs, editors, pooled=False):
    print(f"\n{title}\n{'agent':24s} {'cases':>5s} {'write':>6s} {'train':>6s} {'D':>6s}  95% interval")
    every = []
    for e in editors:
        t = {(r["failure"], r["label"]): (100 * r["T"], r["family"]) for r in runs if r["editor"] == e}
        cases = sorted({c for c, _ in t})
        d = [(t[c, "write"][1], t[c, "write"][0] - t[c, "train"][0]) for c in cases]
        lo, hi = interval(d)
        every += d
        print(f"{e:24s} {len(cases):5d} {r1(mean([t[c, 'write'][0] for c in cases])):6.1f} {r1(mean([t[c, 'train'][0] for c in cases])):6.1f} {r1(mean([x for _, x in d])):+6.1f}  [{r1(lo):+.1f}, {r1(hi):+.1f}]")
    if pooled:
        lo, hi = interval(every)
        print(f"{'all pairs':24s} {len(every):5d} {'':6s} {'':6s} {r1(mean([x for _, x in every])):+6.1f}  [{r1(lo):+.1f}, {r1(hi):+.1f}]")


def main():
    runs = [r for r in read("runs.jsonl") if r["label"] in ("write", "train")]
    first = [r for r in runs if r["study"] == "first test"]
    show("First test (Section 3)", first, ["claude-opus-5-6", "gemini-4-carbon"], pooled=True)
    agents = [r for r in runs if (r["study"].startswith("agents") or r["study"] == "first test") and r["family"] != "n_spf"]
    show("Agents' test (Table 1). gemini-4-carbon-high is Carbon at level high, gemini-4-carbon at medium", agents,
         ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "gemini-helium", "gemini-4-neon", "gemini-4-carbon-high", "claude-sonnet-5-5", "gemini-4-carbon", "gemini-3.8-flash"])
    digits = [r for r in runs if r["study"] == "digits" and not r["family"].endswith("_w")]
    show("Digits test (first three rows of its table)", digits, ["claude-opus-5-6", "claude-sonnet-5-6", "gemini-4-carbon-high"], pooled=True)
    show("27B test (Section 7)", [r for r in runs if r["study"] == "27B"], ["claude-opus-5-6", "gemini-4-carbon"], pooled=True)
    unedited = {f["id"]: f["T_unedited"] for f in read("failures.jsonl")}
    print("\nunedited targets, 41 cases of the agents' test: %.1f%%" % (100 * mean([unedited[c] for c in {r["failure"] for r in agents}])))


if __name__ == "__main__":
    main()
