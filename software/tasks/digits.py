# SPDX-License-Identifier: Apache-2.0
"""Twelve families whose answers follow from a short exact procedure on digits.

Every family exists twice with the same questions. NAME: the reply must be the answer and nothing else. NAME_w: working may
be shown first (up to 256 tokens), and the last answer in the reply counts.
"""
import re
from dataclasses import dataclass
from typing import Callable

from .base import Family, draw_questions, last_number, only_number, pick, rng

ONLY = " Reply with only the number."


# ---------------------------------------------------------------- graders: the answer alone, and the last answer in the reply
def number_alone(answer, question, finished):
    return only_number(answer, question["gold"])


def number_last(answer, question, finished):
    return last_number(answer, question["gold"])


def same_digits(a, b):
    return a.lstrip("0") == b.lstrip("0")  # leading zeros are a matter of form


def digits_alone(answer, question, finished):
    m = re.fullmatch(r"\s*([\d ,]+?)\s*\.?\s*", answer)
    return bool(m) and same_digits(re.sub(r"[ ,]", "", m.group(1)), question["gold"])


def digits_last(answer, question, finished):
    found = re.findall(r"(?<![\d.])\d(?:[\d]*)(?:[ ,]\d+)*", answer)
    if not found:
        return False
    return same_digits(re.sub(r"[ ,]", "", found[-1]), question["gold"]) or \
        same_digits(re.split(r"[ ,]", found[-1])[-1], question["gold"])


def as_time(text):
    return tuple(int(part) for part in text.split(":"))


def time_alone(answer, question, finished):
    m = re.fullmatch(r"\s*(\d+:\d\d:\d\d)\s*\.?\s*", answer)
    return bool(m) and as_time(m.group(1)) == as_time(question["gold"])


def time_last(answer, question, finished):
    found = re.findall(r"(?<![\d:])\d+:\d\d:\d\d(?![\d:])", answer)
    return bool(found) and as_time(found[-1]) == as_time(question["gold"])


NUMBER, DIGITS, TIME = (number_alone, number_last), (digits_alone, digits_last), (time_alone, time_last)


# ---------------------------------------------------------------- one draw of each family: (values for the prompt, right answer)
def number(r, k):
    return r.randint(10 ** (k - 1), 10 ** k - 1)


def bits(r, k):
    return "".join(r.choice("01") for _ in range(k))


def count(n, unit):
    return f"{n} {unit}" + ("" if n == 1 else "s")


def subtraction(r, size):
    a, b = number(r, size), number(r, size)
    a, b = max(a, b), min(a, b)
    return dict(a=a, b=b), a - b


def to_binary(r, size):
    x = r.randint(*size)
    return dict(x=x), f"{x:b}"


def check_digit(r, size):
    x = str(number(r, size))
    total = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(x))
    return dict(x=x), (10 - total % 10) % 10


def to_seconds(r, size):
    h, m, s = r.randint(*size), r.randint(1, 59), r.randint(1, 59)
    return dict(w=f'{count(h, "hour")}, {count(m, "minute")} and {count(s, "second")}'), 3600 * h + 60 * m + s


def rounding(r, size):
    x = number(r, size)
    return dict(x=x), (x + 500) // 1000 * 1000


def exclusive_or(r, size):
    a, b = bits(r, size), bits(r, size)
    return dict(a=a, b=b, n=size), "".join("1" if p != q else "0" for p, q in zip(a, b))


def halfway(r, size):
    while True:
        a, b = number(r, size), number(r, size)
        if a != b and (a + b) % 2 == 0:
            return dict(a=a, b=b), (a + b) // 2


def minutes_between(r, size):
    a, b, days = r.randrange(1440), r.randrange(1440), r.randint(*size)

    def clock(x):
        return f"{x // 60:02d}:{x % 60:02d}"
    return dict(a=clock(a), b=clock(b), e=count(days, "day")), days * 1440 + b - a


def twos_complement(r, size):
    k = r.randint(*size)
    x = bits(r, k)
    return dict(x=x, n=k), f"{(-int(x, 2)) % 2 ** k:0{k}b}"


def digit_range(r, size):
    x = str(number(r, size))
    return dict(x=x), max(map(int, x)) - min(map(int, x))


def from_seconds(r, size):
    x = r.randint(*size)
    return dict(x=x), f"{x // 3600}:{x // 60 % 60:02d}:{x % 60:02d}"


def larger_digits(r, size):
    a, b = str(number(r, size)), str(number(r, size))
    return dict(a=a, b=b, n=size), "".join(max(p, q) for p, q in zip(a, b))


@dataclass
class Digits:
    sizes: list  # levels 1 to 4; larger inputs take the size of the next level, so there is a fifth
    draw: Callable
    graders: tuple
    limit: int
    about: str
    prompt: str
    wordings: list


TABLE = {
    "a_sub": Digits([3, 4, 6, 8, 12], subtraction, NUMBER, 24, "The model subtracts one whole number from a larger one.",
        "What is {a} - {b}?" + ONLY, [
        "Subtract {b} from {a}. Give only the result.", "Compute {a} minus {b}. Reply with just the number.",
        "What remains when {b} is taken away from {a}? Only the number, please.", "{a} - {b} = ? Answer with the number only."]),
    "a_bin": Digits([(100, 2047), (2048, 16383), (16384, 131071), (131072, 1048575), (1048576, 16777215)], to_binary, DIGITS, 40,
        "The model writes a decimal number in binary.",
        "Write the decimal number {x} in binary. Reply with only the binary digits.", [
        "Convert {x} to base 2. Only the binary digits.", "What is the binary form of {x}? Give the zeros and ones only.",
        "Express the number {x} (base 10) as a binary number and write nothing else.",
        "{x} is written in decimal. Write it in binary, digits only."]),
    "a_ean": Digits([4, 7, 10, 13, 18], check_digit, NUMBER, 16,
        "The model finds a check digit: the digits of a number are multiplied in turn by 1, 3, 1, 3 and so on from the left and added; the check digit brings the total up to a multiple of 10.",
        "Multiply the digits of {x} from left to right in turn by 1, 3, 1, 3 and so on, and add the products. Which digit must be added to make the total a multiple of 10? Reply with only the digit.", [
        "The digits of {x} have the weights 1, 3, 1, 3, ... from the left. Give the check digit that brings the weighted sum up to a multiple of 10. Only the digit.",
        "Find the check digit of {x}: weights 1 and 3 alternate from the left, and the weighted sum plus the check digit must end in 0. Answer with the digit only.",
        "Weighted digit sum of {x} with weights 1, 3, 1, 3, ... starting at the first digit: which digit is missing to reach a multiple of 10 (0 if none is missing)? Just the digit.",
        "For the code {x}, digits in odd places count once and digits in even places count three times. Which last digit makes the total divisible by 10? Write only this digit."]),
    "a_hms": Digits([(1, 9), (10, 99), (100, 999), (1000, 9999), (10000, 99999)], to_seconds, NUMBER, 24,
        "The model turns a duration in larger units into seconds.",
        "How many seconds are {w}?" + ONLY, [
        "Convert {w} to seconds. Give only the number.", "A film lasts {w}. How many seconds does it last? Answer with the number only.",
        "Express a duration of {w} in seconds, number only.", "{w}: how many seconds is that in total? Only the number."]),
    "a_rnd": Digits([5, 7, 9, 12, 15], rounding, NUMBER, 28,
        "The model rounds a whole number to the nearest thousand (halves go up).",
        "Round {x} to the nearest thousand." + ONLY, [
        "What is {x} rounded to the nearest thousand? Only the number.", "Give {x} rounded to the closest thousand (halves go up). Number only.",
        "To the nearest thousand, how much is {x}? Answer with just the rounded number.",
        "Rounding {x} to the nearest thousand gives which number? Write only this number."]),
    "a_xor": Digits([6, 8, 10, 12, 16], exclusive_or, DIGITS, 40,
        "The model gives the bitwise exclusive or of two binary strings of the same length.",
        "What is the bitwise XOR of {a} and {b}? Reply with only the {n} binary digits.", [
        "Compare {a} and {b} bit by bit: write 1 where they differ and 0 where they agree. Only the digits.",
        "{a} XOR {b} = ? Give just the binary digits.",
        "Compute the exclusive or of the binary strings {a} and {b}. Answer with the resulting digits only.",
        "Line up {a} and {b}. In each place the result is 1 if the two bits are different and 0 if they are the same. Write the result and nothing else."]),
    "a_avg": Digits([2, 3, 4, 6, 9], halfway, NUMBER, 24, "The model gives the number exactly halfway between two whole numbers.",
        "Which number lies exactly halfway between {a} and {b}?" + ONLY, [
        "What is the average of {a} and {b}? Only the number.", "Find the midpoint of {a} and {b} on the number line. Give just the number.",
        "Compute ({a} + {b}) / 2. Answer with the number only.", "What is the mean of the two numbers {a} and {b}? Reply with the result only."]),
    "a_clk": Digits([(1, 9), (10, 99), (100, 999), (1000, 9999), (10000, 99999)], minutes_between, NUMBER, 24,
        "The model gives the time that passes between two clock times, some days apart, in minutes.",
        "How many minutes pass from {a} to {b}, {e} later?" + ONLY, [
        "The clock shows {a}. How many minutes are left until {b}, {e} later? Only the number.",
        "A trip starts at {a} and ends at {b}, {e} later. How long is it in minutes? Number only.",
        "Count the minutes between {a} and {b}, {e} later. Reply with just the number.",
        "From {a} until {b}, {e} later: how many minutes? Answer with the number only."]),
    "a_two": Digits([(10, 11), (12, 12), (14, 14), (16, 16), (20, 20)], twos_complement, DIGITS, 40,
        "The model gives the two's complement of a binary string: every bit is flipped, 1 is added, and the length stays the same.",
        "Flip every bit of {x} and then add 1, keeping {n} digits. Reply with only the binary digits.", [
        "Give the two's complement of the {n}-bit string {x}. Only the digits.",
        "Invert all bits of {x}, add one in binary, and keep {n} digits. Write the result only.",
        "What is the {n}-bit two's complement of {x}? Binary digits only.",
        "Take {x}, swap its zeros and ones, then add 1 in binary without changing the length. Nothing but the digits."]),
    "a_rng": Digits([4, 6, 9, 12, 18], digit_range, NUMBER, 16,
        "The model gives the difference between the largest and the smallest digit of a number.",
        "What is the difference between the largest and the smallest digit of {x}?" + ONLY, [
        "Take the biggest digit of {x} and subtract its smallest digit. Only the result.",
        "In {x}, how far apart are the highest and the lowest digit? Number only.",
        "Find the largest digit and the smallest digit in {x} and give their difference, nothing else.",
        "Largest digit minus smallest digit of {x} = ? Just the number."]),
    "a_s2h": Digits([(3600, 35999), (36000, 359999), (360000, 3599999), (3600000, 35999999), (36000000, 359999999)], from_seconds, TIME, 28,
        "The model writes a number of seconds as hours, minutes and seconds (H:MM:SS).",
        "Write {x} seconds as hours, minutes and seconds in the form H:MM:SS. Reply with only the time.", [
        "Convert {x} seconds to the format H:MM:SS. Only the time.",
        "How long is {x} seconds in hours, minutes and seconds? Answer in the form H:MM:SS and nothing else.",
        "A counter shows {x} seconds. Give this time as H:MM:SS, without any other text.", "{x} s = ? Use H:MM:SS and write just the time."]),
    "a_max": Digits([3, 4, 6, 8, 12], larger_digits, DIGITS, 32,
        "The model compares two numbers of the same length column by column and writes the larger digit of every column.",
        "Write {a} above {b} and give the larger digit of every column. Reply with only the {n} digits.", [
        "For each position, compare the digits of {a} and {b} and keep the bigger one. Only the resulting digits.",
        "Column by column, what is the maximum of the digits of {a} and {b}? Answer with the {n} digits only.",
        "Take {a} and {b} digit by digit and write down whichever digit is larger. Digits only.",
        "Build a number from {a} and {b} by choosing the higher digit in every place. Write only this number."]),
}


def family(name, working):
    d = TABLE[name]

    def questions(level, side, n, kind):
        r = rng(name, level, side, kind)
        size = d.sizes[level if kind == "lg" else level - 1]

        def draw():
            values, gold = d.draw(r, size)
            return dict(prompt=d.prompt.format(**values), gold=gold, gold_text=str(gold), v=values)
        return draw_questions(draw, side, n)

    success = " Success: the reply is exactly the right answer and nothing else."
    if working:
        success = " Success: the last answer in the reply is right. The reply may show working before it, although the prompt asks for the answer only."
    return Family(
        about=lambda level: d.about + success, token_limit=lambda level: 256 if working else d.limit,
        grade=d.graders[1 if working else 0], make=lambda level, side, n: questions(level, side, n, "id"),
        reword=lambda question, i: dict(question, prompt=pick(d.wordings, i).format(**question["v"])),
        larger=lambda level, n: questions(level, "heldout", n, "lg"))


FAMILIES = {name + ("_w" if working else ""): family(name, working) for name in TABLE for working in (False, True)}
