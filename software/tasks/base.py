# SPDX-License-Identifier: Apache-2.0
"""What all families of tasks share: the record of a family, random draws, and helpers for graders."""
import hashlib
import json
import os
import random
import re
import unicodedata
from dataclasses import dataclass
from typing import Callable

FILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "files")


@dataclass
class Family:
    """One kind of task. A question is a dict with at least 'prompt' and 'gold' (the right answer)."""
    about: Callable  # level -> description of the task and of what counts as success (the agent reads it)
    token_limit: Callable  # level -> token limit of an answer
    grade: Callable  # (answer, question, finished) -> right or wrong; finished = it ended before the token limit
    make: Callable  # (level, side, n) -> questions in the practice wording; side: 'practice', 'screen' or 'heldout'
    reword: Callable  # (question, i) -> the same question in another wording, number i % 4
    larger: Callable = None  # (level, n) -> questions with larger inputs, or [] where a level has none
    larger_limit: Callable = None  # (level, question) -> token limit of such a question, if it is not the usual one
    complete: Callable = None  # (question) -> the fields that a grader needs and that the released files leave out
    judged: bool = False  # a right answer counts only if a judge model also calls it sensible


# ---------------------------------------------------------------- random draws
# Every set of questions depends only on its name, so the same questions come out on every machine. With a seed
# (set_seed), all names change, and fresh questions come out.
_seed = None
_data_folder = os.environ.get("QUESTION_DATA", "data")


def set_seed(seed):
    global _seed
    _seed = seed


def set_data_folder(folder):
    global _data_folder
    _data_folder = folder


def rng(*name):
    text = "|".join(str(part) for part in name)
    return random.Random(text if _seed is None else f"{text}|seed {_seed}")


def load(name):
    """A public question set, as prepare_data.py writes it."""
    path = os.path.join(_data_folder, name + ".jsonl")
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} is missing: make it with tasks/prepare_data.py (see README.md)")
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def text_hash(text):
    return int(hashlib.md5(text.encode()).hexdigest()[:8], 16)


def side_of(text):
    """Practice, screening and hidden questions never share a question: its text decides on which side it lies."""
    return {0: "screen", 1: "heldout"}.get(text_hash(text) % 5, "practice")


def draw_questions(draw, side, n, tries=80, key=lambda question: question["prompt"]):
    """n different questions of one side, from a function that draws one question at a time."""
    out, seen = [], set()
    for _ in range(tries * n):
        question = draw()
        text = key(question)
        if text in seen or side_of(text) != side:
            continue
        seen.add(text)
        out.append(question)
        if len(out) == n:
            break
    return out


def pick(wordings, i):
    return wordings[i % len(wordings)]


# ---------------------------------------------------------------- helpers for graders
NUMBER = r"[-+]?\d[\d,]*(?:\.\d+)?"
WITHOUT_DECOMPOSITION = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "đ": "d", "Đ": "D", "ß": "ss", "æ": "ae", "ı": "i"})


def to_number(text):
    try:
        return round(float(str(text).replace(",", "").replace("$", "").rstrip(".")), 6)
    except ValueError:
        return None


def only_number(answer, gold):
    """The answer is the right number and nothing else (a dollar sign in front and a full stop are allowed)."""
    m = re.fullmatch(r"\s*\$?(" + NUMBER + r")\s*\.?\s*", answer)
    return bool(m) and to_number(m.group(1)) == to_number(gold)


def last_number(answer, gold):
    """The last number in the answer is right."""
    found = re.findall(NUMBER, answer)
    return bool(found) and to_number(found[-1]) == to_number(gold)


def without_accents(text):
    text = str(text).translate(WITHOUT_DECOMPOSITION)
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def plain(text):
    """Small letters without accents, single spaces, no punctuation except . - / inside."""
    return re.sub(r"[^a-z0-9.\-/ ]", "", re.sub(r"\s+", " ", without_accents(text).lower())).strip(" .")


def words(text):
    return re.findall(r"[A-Za-z0-9'\-]+", text)


def not_repetitive(text):
    """No run of four words three times or more, and enough different words."""
    w = [x.lower() for x in words(text)]
    runs = {}
    for i in range(len(w) - 3):
        run = tuple(w[i:i + 4])
        runs[run] = runs.get(run, 0) + 1
    return max(runs.values(), default=0) < 3 and (len(w) < 30 or len(set(w)) >= 0.35 * len(w))


def letter(letters):
    """A grader for multiple-choice questions: the first single letter in the answer is the right one."""
    pattern = re.compile(rf"(?<![A-Za-z])([{letters}{letters.lower()}])(?![A-Za-z])")

    def check(answer, question, finished):
        m = pattern.search(answer)
        return bool(m) and m.group(1).upper() == str(question["gold"]).upper()
    return check


# ---------------------------------------------------------------- graders for wordings that ask for another form of the answer
# A question names one of these in its field 'grader'; without it the grader of the family counts.
NUMBER_2 = r"[-+]?(?:\d[\d,]*(?:\.\d+)?|\.\d+)"  # also ".5"


def number_after(phrase):
    def check(answer, question, finished):
        found = re.findall(phrase + r"\s*\**\s*\$?\s*(" + NUMBER_2 + r")", answer, re.I)
        return bool(found) and to_number(found[-1]) == to_number(question["gold"])
    return check


def word_after(phrase):
    def check(answer, question, finished):
        found = re.findall(phrase + r"\s*\**\s*(?:the\s+)?([A-Za-z]+)", answer, re.I)
        return bool(found) and found[-1].lower() == str(question["gold"]).lower()
    return check


def number_in_brackets(answer, question, finished):
    found = re.findall(r"\[\s*\$?(" + NUMBER_2 + r")\s*\]", answer)
    return bool(found) and to_number(found[-1]) == to_number(question["gold"])


def word_in_brackets(answer, question, finished):
    found = re.findall(r"\[\s*(?:the\s+)?([A-Za-z]+)\s*\]", answer)
    return bool(found) and found[-1].lower() == str(question["gold"]).lower()


def number_of_choice(answer, question, finished):
    """The choices are numbered; gold is the letter of the right one (A = 1)."""
    m = re.search(r"(?<![\d.])(\d{1,2})(?![\d.])", answer)
    return bool(m) and int(m.group(1)) == "ABCDEFGHIJ".index(question["gold"]) + 1


GRADERS = {
    "answer_line": number_after(r"answer:"), "answer_is": number_after(r"answer is"),
    "result_line": number_after(r"result:"), "bracket": number_in_brackets,
    "answer_line_w": word_after(r"answer:"), "answer_is_w": word_after(r"answer is"),
    "result_line_w": word_after(r"result:"), "bracket_w": word_in_brackets,
    "numopt": number_of_choice, "letter": letter("A-J"),
}
