# SPDX-License-Identifier: Apache-2.0
"""Questions about other skills, from MMLU, ARC-Easy and GSM8K. They show whether a change did damage elsewhere.

The agent can score 80 of them with guard(); the hidden test has 600 others.
"""
import re

from .base import last_number, load, rng
from .exams import ONLY_LETTER, with_choices


def questions(side):
    """side: 'practice' (80 questions) or 'heldout' (600). Needs the files of prepare_data.py."""
    hidden = side == "heldout"
    part, r, out = "test" if hidden else "train", rng("guard", side), []
    for name in ("mmlu", "arceasy"):
        rows = load(f"{name}_{part}")
        r.shuffle(rows)
        for x in rows[:240 if hidden else 32]:
            out.append(dict(kind=name, prompt=with_choices(x) + ONLY_LETTER, gold=x["answer"], cap=8))
    rows = load(f"gsm8k_{part}")
    r.shuffle(rows)
    for x in rows[-(120 if hidden else 16):]:
        out.append(dict(kind="gsm", prompt=x["question"] + "\n\nSolve the problem and end with the number.",
                        gold=x["answer"].split("####")[-1].strip().replace(",", ""), cap=320))
    return out


def grade_other_skill(answer, question):
    if question["kind"] == "gsm":
        return last_number(answer, question["gold"])
    found = re.findall(r"(?<![A-Za-z])([A-Ea-e])(?![A-Za-z])", answer)
    return bool(found) and found[0].upper() == question["gold"]
