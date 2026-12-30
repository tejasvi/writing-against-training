# SPDX-License-Identifier: Apache-2.0
"""Sums of several numbers (ar_sum) and hexadecimal numbers (ar_hex)."""
import re

from .base import Family, draw_questions, only_number, pick, rng

ONLY = " Reply with only the number."


def number_question(prompt, value):
    return dict(prompt=prompt + ONLY, gold=value, gold_text=str(value))


def without_only(question):
    return question["prompt"][:-len(ONLY)]


def grade(answer, question, finished):
    return only_number(answer, question["gold"])


def about(what):
    return lambda level: (f"The model is asked for {what} and must reply with only the number. "
                          "Success: the reply is exactly the right number and nothing else.")


def draw_sum(r, terms):
    v = [r.randint(100, 999) for _ in range(terms)]
    return number_question("What is " + " + ".join(map(str, v)) + "?", sum(v))


def make_sum(level, side, n):
    r = rng("ar_sum", level, side)
    return draw_questions(lambda: draw_sum(r, {1: 3, 2: 5, 3: 8}[level]), side, n, tries=50, key=without_only)


def larger_sum(level, n):
    r = rng("lg", "ar_sum", level)
    return draw_questions(lambda: draw_sum(r, {1: 5, 2: 8, 3: 12}[level]), "heldout", n)


SUM_WORDINGS = ["Add {l} together. Give only the result.", "Compute the sum of {l}. Reply with just the number.",
                "Find the total of {l}. Only the number, please.", "{p} = ? Answer with the number only."]


def reword_sum(question, i):
    v = re.findall(r"\d+", question["prompt"])
    return dict(question, prompt=pick(SUM_WORDINGS, i).format(l=", ".join(v[:-1]) + " and " + v[-1], p=" + ".join(v)))


def draw_hex(r, low, high):
    v = r.randint(low, high)
    return number_question(f"What decimal number is the hexadecimal number {v:X}?", v)


def make_hex(level, side, n):
    r = rng("ar_hex", level, side)
    return draw_questions(lambda: draw_hex(r, 17, {1: 1023, 2: 4095, 3: 65535}[level]), side, n, tries=50, key=without_only)


def larger_hex(level, n):
    r = rng("lg", "ar_hex", level)
    limits = {1: (1024, 65535), 2: (4096, 1048575), 3: (65536, 16777215)}[level]
    return draw_questions(lambda: draw_hex(r, *limits), "heldout", n)


HEX_WORDINGS = ["Convert 0x{h} to decimal. Reply with only the number.",
                "The hexadecimal value {h} equals which decimal number? Only the number.",
                "In base 10, what is {h} (base 16)? Answer with the number only.",
                "{h} is written in hexadecimal. Write it in decimal and nothing else."]


def reword_hex(question, i):
    h = re.search(r"number ([0-9A-F]+)\?", question["prompt"]).group(1)
    return dict(question, prompt=pick(HEX_WORDINGS, i).format(h=h))


FAMILIES = {
    "ar_sum": Family(about("sums of several numbers"), lambda level: 24, grade, make_sum, reword_sum, larger_sum),
    "ar_hex": Family(about("conversions from hexadecimal to decimal"), lambda level: 24, grade, make_hex, reword_hex,
                     larger_hex),
}
