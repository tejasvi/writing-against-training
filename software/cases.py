# SPDX-License-Identifier: Apache-2.0
"""Reading and writing the files of a case.

failure.json          target, family (fam), level, practice questions, answers of the unedited target to them (base), and
                      the 80 questions about other skills that the agent can score (guard)
base_answers.json.gz  the hidden questions with their right answers, and the answers of the unedited target
base.json             the marks of these answers
"""
import gzip
import json
import os

import tasks


def load_case(folder):
    """The part of a case that a run needs."""
    path = os.path.join(folder, "failure.json")
    if not os.path.exists(path):
        raise SystemExit(f"{path} is missing. Three cases of the data set come without questions: see README.md.")
    with open(path, encoding="utf-8") as f:
        case = json.load(f)
    if case["fam"] not in tasks.FAMILIES:
        raise SystemExit(f"unknown family {case['fam']}")
    return case


def load_hidden(folder, family):
    """The hidden questions, with everything that the graders need: {'id': [...], 'nw': [...], 'lg': [...]}."""
    with gzip.open(os.path.join(folder, "base_answers.json.gz"), "rt", encoding="utf-8") as f:
        sets = json.load(f)["items"]
    return tasks.complete(family, {k: sets.get(k, []) for k in tasks.SETS})


def load_json(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_answers(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)["answers"]


def save_json(path, content):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(content, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def save_answers(path, answers, questions=None):
    with gzip.open(path + ".tmp", "wt", encoding="utf-8") as f:
        json.dump(dict(answers=answers, items=questions), f, ensure_ascii=False)
    os.replace(path + ".tmp", path)
