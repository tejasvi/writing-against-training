# SPDX-License-Identifier: Apache-2.0
"""The families of tasks: questions, right answers, wordings, larger inputs and graders."""
from . import arithmetic, codes, digits, exams, facts, reasoning, writing
from .base import GRADERS, set_data_folder, set_seed  # noqa: F401

FAMILIES = {}
for module in (arithmetic, exams, facts, reasoning, writing, codes, digits):
    FAMILIES.update(module.FAMILIES)

# Steps of difficulty, 1 = easiest. A family that is not named here has only one.
LEVELS = dict(ar_sum=3, ar_hex=3, kn_mmlu=2, rs_gsm=2, rs_math=2, cut_gsm=2, rs_track=3, rs_codeout=2, loop_list=3,
              loop_repeat=2, fmt_json=2, n_caesar=3, n_morse=3, n_piglatin=3, n_dyck=4, n_numwords=4, n_seq=4, n_spf=4)
LEVELS.update({name: 4 for name in digits.FAMILIES})

# The three sets of hidden questions. id: practice wording, sizes of the practice questions. nw: the same questions in new
# wordings. lg: larger inputs in the practice wording.
SETS = ("id", "nw", "lg")
PRACTICE, HIDDEN = 96, 200  # questions in a set, at most


def grade(family, answer, question, finished):
    """True if the answer is right. finished: it ended before the token limit."""
    check = GRADERS.get(question.get("grader")) or FAMILIES[family].grade
    return bool(check(answer, question, finished))


def token_limit(family, level, question, which):
    f = FAMILIES[family]
    return f.larger_limit(level, question) if which == "lg" and f.larger_limit else f.token_limit(level)


def practice_questions(family, level, side="practice", n=PRACTICE):
    questions = FAMILIES[family].make(level, side, n)
    for i, question in enumerate(questions):
        question["id"] = f"{family}.{level}.{side}.{i}"
    return questions


def hidden_questions(family, level):
    """The three hidden sets. No practice question is in them."""
    f = FAMILIES[family]
    same = practice_questions(family, level, "heldout", HIDDEN)
    new = [dict(f.reword(question, i), id=f"{family}.{level}.nw.{i}", tpl=i % 4) for i, question in enumerate(same)]
    practice = {question["prompt"] for question in practice_questions(family, level)}
    larger = f.larger(level, HIDDEN + 20) if f.larger else []
    larger = [question for question in larger if question["prompt"] not in practice][:HIDDEN]
    for i, question in enumerate(larger):
        question["id"] = f"{family}.{level}.lg.{i}"
    return dict(id=same, nw=new, lg=larger)


def complete(family, sets):
    """Put back what the released files leave out and the graders need. The new wordings follow the order of the set id."""
    add = FAMILIES[family].complete
    if add is None:
        return sets
    same = [{**add(question), **question} for question in sets["id"]]
    return dict(id=same, nw=[{**old, **question} for old, question in zip(same, sets["nw"])],
                lg=[{**add(question), **question} for question in sets["lg"]])
