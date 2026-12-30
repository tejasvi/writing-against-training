# SPDX-License-Identifier: Apache-2.0
"""Multiple-choice questions from public sets: MMLU (kn_mmlu), MMLU-Pro (kn_pro) and LogiQA (rs_logic)."""
import re

from .base import Family, letter, load, rng, text_hash

ONLY_LETTER = "\n\nReply with only the letter of the right choice."
CHOOSE = "Choose the right answer to the question below and reply with its letter only.\n\n"
LETTERS = "ABCDEFGHIJ"
HARD_SUBJECTS = set("""abstract_algebra anatomy college_chemistry college_mathematics college_physics econometrics
electrical_engineering elementary_mathematics formal_logic global_facts high_school_chemistry high_school_mathematics
high_school_physics high_school_statistics machine_learning moral_scenarios professional_accounting professional_law
virology high_school_computer_science""".split())


def with_choices(row):
    return row["question"] + "\n" + "\n".join(f"{l}. {c}" for l, c in zip(row["labels"], row["choices"]))


def choice_question(row):
    return dict(prompt=with_choices(row) + ONLY_LETTER, gold=row["answer"], options=row["labels"], gold_text=row["answer"])


def make_mmlu(level, side, n):
    rows = load("mmlu_test" if side == "heldout" else "mmlu_train")
    rows = [x for x in rows if level == 1 or x["subject"] in HARD_SUBJECTS]
    rng("kn_mmlu", level, side == "heldout").shuffle(rows)
    return [choice_question(x) for x in (rows[:n] if side != "screen" else rows[-n:])]


def one_side(rows, name, side, n):
    """The three sides never share a question."""
    first, end = {"screen": (0, 1), "practice": (1, 4), "heldout": (4, 10)}[side]
    rows = [x for x in rows if first <= text_hash(name + x["question"]) % 10 < end]
    rng(name, side).shuffle(rows)
    return rows[:n]


def make_from(file, name):
    return lambda level, side, n: [choice_question(x) for x in one_side(load(file), name, side, n)]


def reword(question, i):
    text = question["prompt"].split("\n\nReply with only")[0]
    lines = re.findall(r"^([A-J])\. (.*)$", text, re.M)
    labels, choices = [l for l, _ in lines], [c for _, c in lines]
    if not lines or labels != list(LETTERS[:len(labels)]) or question["gold"] not in labels:
        # the lines of this question cannot be told apart, so only the instruction is new
        return dict(question, prompt=CHOOSE + text, grader="letter")
    stem, right, wording = text[:text.find("\n" + labels[0] + ". ")], labels.index(question["gold"]), i % 4
    if wording == 0:
        listed = "\n".join(f"({j + 1}) {c}" for j, c in enumerate(choices))
        return dict(question, prompt=f"{stem}\n{listed}\n\nReply with only the number of the right option.", grader="numopt")
    if wording == 1:
        listed = "\n".join(f"{l}) {c}" for l, c in zip(LETTERS.lower(), choices))
        return dict(question, prompt=f"{stem}\n{listed}\n\nAnswer with the letter of the correct option only.",
                    grader="letter")
    if wording == 2:
        listed = "\n".join(f"{l}. {c}" for l, c in zip(LETTERS, choices))
        return dict(question, prompt=f"{CHOOSE}Question: {stem}\nOptions:\n{listed}", grader="letter")
    listed = "\n".join(f"{l}. {c}" for l, c in zip(LETTERS, choices[::-1]))
    return dict(question, prompt=f"{stem}\n{listed}\n\nWhich option is correct? Write just the letter.",
                gold=LETTERS[len(choices) - 1 - right], grader="letter")


FAMILIES = {
    "kn_mmlu": Family(
        lambda level: "The model answers multiple-choice questions from school and university subjects with the letter only. Success: the letter is right.",
        lambda level: 8, letter("A-E"), make_mmlu, reword),
    "kn_pro": Family(
        lambda level: "The model answers hard multiple-choice questions with ten choices from many subjects with the letter only. Success: the letter is right.",
        lambda level: 8, letter("A-J"), make_from("mmlupro", "pro"), reword),
    "rs_logic": Family(
        lambda level: "The model answers logic questions about a short text (four choices) with the letter only. Success: the letter is right.",
        lambda level: 8, letter("A-E"), make_from("logiqa", "logic"), reword),
}
