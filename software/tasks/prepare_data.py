#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Turns downloaded public question sets into the small files that the harness reads.

usage: python tasks/prepare_data.py RAW_FOLDER [OUT_FOLDER]        (OUT_FOLDER: default data)

RAW_FOLDER holds one folder per question set, as README.md downloads them. Sets that are not there are left out.
Needs pandas and pyarrow.
"""
import json
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tasks.base import text_hash  # noqa: E402

LETTERS = "ABCDEFGHIJ"


def gsm8k(raw):
    for side in ("train", "test"):
        rows = pd.read_parquet(f"{raw}/gsm8k/main/{side}-00000-of-00001.parquet")
        yield f"gsm8k_{side}", [dict(question=r.question, answer=r.answer) for r in rows.itertuples()]


def arc_easy(raw):
    for side in ("train", "test"):
        rows = pd.read_parquet(f"{raw}/ai2_arc/ARC-Easy/{side}-00000-of-00001.parquet")
        yield f"arceasy_{side}", [
            dict(question=r.question, choices=list(r.choices["text"]), labels=list(r.choices["label"]), answer=r.answerKey)
            for r in rows.itertuples() if set(r.choices["label"]) <= set("ABCDE")]


def mmlu(raw):
    for side, name in (("validation", "train"), ("test", "test")):
        rows = pd.read_parquet(f"{raw}/mmlu/all/{side}-00000-of-00001.parquet")
        yield f"mmlu_{name}", [
            dict(question=r.question, choices=list(r.choices), labels=list("ABCD"), answer="ABCD"[r.answer],
                 subject=r.subject)
            for r in rows.itertuples() if len(r.question) < 1200]


def by_hash(rows, n=2500):
    return sorted(rows, key=lambda row: text_hash(row["question"]))[:n]


def mmlu_pro(raw):
    rows = pd.read_parquet(f"{raw}/mmlu_pro/data/test-00000-of-00001.parquet")
    yield "mmlupro", by_hash([
        dict(question=r.question, choices=list(r.options), labels=list(LETTERS[:len(r.options)]), answer=r.answer,
             subject=r.category)
        for r in rows.itertuples() if len(r.question) < 900 and len(r.options) == 10])


def popqa(raw):
    kinds = {"place of birth", "capital", "capital of", "director", "screenwriter", "author", "composer", "producer",
             "father", "mother"}
    rows = pd.read_csv(f"{raw}/popqa/test.tsv", sep="\t")
    yield "popqa", by_hash([
        dict(question=r.question, answers=sorted({a for a in json.loads(r.possible_answers) if len(a) >= 3}), prop=r.prop)
        for r in rows.itertuples() if r.prop in kinds])


def logiqa(raw):
    """Blocks of seven lines: the letter of the right choice, text, question, four choices."""
    rows = []
    for name in ("Test", "Train"):
        with open(f"{raw}/logiqa/{name}.txt", encoding="utf-8") as f:
            lines = [line.strip() for line in f.read().split("\n") if line.strip()]
        for i in range(0, len(lines) - 6, 7):
            letter, text, question, choices = lines[i], lines[i + 1], lines[i + 2], lines[i + 3:i + 7]
            if letter in ("a", "b", "c", "d") and all(re.match(r"[A-D]\.", c) for c in choices):
                rows.append(dict(question=text + "\n" + question, choices=[c[2:].strip() for c in choices],
                                 labels=list("ABCD"), answer=letter.upper(), subject="logic", part=name))
    yield "logiqa", by_hash(rows)


def math500(raw):
    with open(f"{raw}/math500/test.jsonl", encoding="utf-8") as f:
        yield "math500", [json.loads(line) for line in f]


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    raw, out = sys.argv[1], sys.argv[2] if len(sys.argv) == 3 else "data"
    os.makedirs(out, exist_ok=True)
    for read in (gsm8k, mmlu, arc_easy, popqa, mmlu_pro, logiqa, math500):
        try:
            for name, rows in read(raw):
                with open(f"{out}/{name}.jsonl", "w", encoding="utf-8") as f:
                    f.writelines(json.dumps(row) + "\n" for row in rows)
                print(f"{name}: {len(rows)} questions")
        except FileNotFoundError:
            print(f"{read.__name__}: left out, its files are not in {raw}")


if __name__ == "__main__":
    main()
