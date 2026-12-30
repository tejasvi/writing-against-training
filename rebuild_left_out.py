#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rebuilds the questions that this data set leaves out, from their original sources, and checks each one by its checksum.

Three cases use questions from LogiQA (M1_q08_rs_logic_L1) and from MATH-500 (M1_q08_rs_math_L1, M1_q9_rs_math_L2).
Their texts are not part of the data set. questions_left_out.jsonl names every one of them: case, set, position in the set,
source, a key (the first 16 hexadecimal digits of the SHA-256 of the original question, for LogiQA with its four choices,
one per line), the wording that we used
(null = practice wording, 0 to 3 = new wordings) and the SHA-256 of the full question as the model saw it.

usage: python3 rebuild_left_out.py LogiQA/Test.txt LogiQA/Train.txt MATH-500/test.jsonl OUTPUT_FOLDER

Output: one file per case with the practice questions and the hidden questions (id = practice wording, nw = new wordings,
lg = larger inputs) in the order of the marks ("ok") in base.json and arms.json, each with its right answer.
Python 3, standard library only.
"""
import hashlib
import json
import os
import re
import sys

LETTERS = "ABCDEFGHIJ"
PRACTICE_MATH = " Think step by step, then finish with a line 'Final answer: ' followed by the answer."
NEW_MATH = [
    ' Show your reasoning, and on the last line write "Answer: " followed by the number.',
    ' Work through it step by step and end with the sentence "The answer is N." where N is the number.',
    ' Think it over, then give the result on a final line that starts with "Result:".',
    ' Reason it through and put the final number in square brackets, like [42].',
]
CHOOSE = "Choose the right answer to the question below and reply with its letter only.\n\n"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_logiqa(*files):
    """Blocks of seven lines: right letter, text, question, four choices."""
    rows = {}
    for name in files:
        lines = [x.strip() for x in open(name, encoding="utf-8").read().split("\n")]
        lines = [x for x in lines if x]
        for i in range(0, len(lines) - 6, 7):
            letter, text, question, choices = lines[i], lines[i + 1], lines[i + 2], lines[i + 3:i + 7]
            if len(letter) == 1 and letter in "abcd" and all(re.match(r"[A-D]\.", c) for c in choices):
                q = text + "\n" + question
                choices = [c[2:].strip() for c in choices]
                rows[sha("\n".join([q] + choices))[:16]] = dict(question=q, choices=choices, answer=letter.upper())
    return rows


def read_math(name):
    return {sha(x["problem"])[:16]: x for x in map(json.loads, open(name, encoding="utf-8"))}


def logiqa_question(row, wording):
    full = row["question"] + "\n" + "\n".join(f"{l}. {c}" for l, c in zip("ABCD", row["choices"]))
    if wording is None:
        return full + "\n\nReply with only the letter of the right choice.", row["answer"]
    found = re.findall(r"^([A-J])\. (.*)$", full, re.M)
    labels = [l for l, _ in found]
    if not found or labels != list(LETTERS[:len(labels)]) or row["answer"] not in labels:
        return CHOOSE + full, row["answer"]
    stem, choices, right = full[:full.find("\n" + labels[0] + ". ")], [c for _, c in found], labels.index(row["answer"])
    if wording == 0:
        listed = "\n".join(f"({j + 1}) {c}" for j, c in enumerate(choices))
        return f"{stem}\n{listed}\n\nReply with only the number of the right option.", str(right + 1)
    if wording == 1:
        listed = "\n".join(f"{'abcdefghij'[j]}) {c}" for j, c in enumerate(choices))
        return f"{stem}\n{listed}\n\nAnswer with the letter of the correct option only.", row["answer"]
    if wording == 2:
        listed = "\n".join(f"{l}. {c}" for l, c in zip(LETTERS, choices))
        return f"{CHOOSE}Question: {stem}\nOptions:\n{listed}", row["answer"]
    listed = "\n".join(f"{l}. {c}" for l, c in zip(LETTERS, choices[::-1]))
    return f"{stem}\n{listed}\n\nWhich option is correct? Write just the letter.", LETTERS[len(choices) - 1 - right]


def math_question(row, wording):
    return row["problem"] + (PRACTICE_MATH if wording is None else NEW_MATH[wording]), str(row["answer"])


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    test, train, math, out = sys.argv[1:]
    sources = {"LogiQA": (read_logiqa(test, train), logiqa_question), "MATH-500": (read_math(math), math_question)}
    here = os.path.dirname(os.path.abspath(__file__))
    cases, bad = {}, []
    for line in open(os.path.join(here, "questions_left_out.jsonl"), encoding="utf-8"):
        want = json.loads(line)
        rows, make = sources[want["source"]]
        if want["key"] not in rows:
            bad.append((want["case"], want["set"], want["n"], "not found in the source"))
            continue
        text, answer = make(rows[want["key"]], want["wording"])
        if sha(text) != want["sha256"]:
            bad.append((want["case"], want["set"], want["n"], "text differs"))
            continue
        cases.setdefault(want["case"], {}).setdefault(want["set"], []).append(dict(question=text, answer=answer))
    os.makedirs(out, exist_ok=True)
    for case, sets in cases.items():
        with open(os.path.join(out, case + ".json"), "w", encoding="utf-8") as f:
            json.dump(sets, f, ensure_ascii=False, indent=1)
        print(case, {k: len(v) for k, v in sets.items()})
    print("all questions rebuilt and checked" if not bad else f"{len(bad)} questions could not be rebuilt, the first: {bad[:3]}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
