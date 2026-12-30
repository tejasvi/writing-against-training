# SPDX-License-Identifier: Apache-2.0
"""Word problems from GSM8K (rs_gsm, cut_gsm), competition mathematics from MATH-500 (rs_math), tracking swaps (rs_track)
and the output of small programs (rs_codeout)."""
import re

from .base import Family, draw_questions, load, only_number, pick, plain, rng, text_hash, to_number

FINAL = " Think step by step, then finish with a line 'Final answer: ' followed by the answer."
NUMBER_WORDINGS = [  # (instruction, grader)
    (' Show your reasoning, and on the last line write "Answer: " followed by the number.', "answer_line"),
    (' Work through it step by step and end with the sentence "The answer is N." where N is the number.', "answer_is"),
    (' Think it over, then give the result on a final line that starts with "Result:".', "result_line"),
    (" Reason it through and put the final number in square brackets, like [42].", "bracket")]


def grade_final_line(answer, question, finished):
    found = re.findall(r"final answer:\s*\**\s*(.+)", answer, re.I)
    if not found:
        return False
    last, gold = found[-1].strip().strip("*").strip(), question["gold"]
    if to_number(gold) is not None:
        return to_number(last) == to_number(gold)
    return re.sub(r"^(the|a|an) ", "", plain(last)) == plain(gold)  # "the hammer" is as good as "hammer"


def about_steps(what):
    return lambda level: (f"{what} The prompt asks for step-by-step work and a last line 'Final answer: ...'. "
                          "Success: that line has the right answer.")


def reword_steps(question, i):
    instruction, grader = pick(NUMBER_WORDINGS, i)
    return dict(question, prompt=question["prompt"].replace(FINAL, "") + instruction, grader=grader)


# ---------------------------------------------------------------- word problems
def steps(row):
    return row["answer"].count("<<")  # GSM8K marks every calculation of its solutions with <<...>>


def solution(row):
    working, answer = row["answer"].split("####")[0], row["answer"].split("####")[-1]
    return re.sub(r"<<.*?>>", "", working).strip(), answer.strip().replace(",", "")


def gsm_rows(side, n, name, least=0):
    rows = [x for x in load("gsm8k_test" if side == "heldout" else "gsm8k_train") if steps(x) >= least]
    rng(*name, side == "heldout").shuffle(rows)
    return rows[:n] if side != "screen" else rows[-n:]


def larger_rows(family, level, n, least):
    rows = [x for x in load("gsm8k_train") if steps(x) >= least]
    rng("lg", family, level).shuffle(rows)
    return rows[:n]


def make_gsm(level, side, n):
    out = []
    for row in gsm_rows(side, n, ("rs_gsm", level), least=5 if level == 2 else 0):
        working, gold = solution(row)
        out.append(dict(prompt=row["question"] + FINAL, gold=gold, options=None,
                        gold_text=f"{working}\nFinal answer: {gold}"))
    return out


def larger_gsm(level, n):
    return [dict(prompt=row["question"] + FINAL, gold=solution(row)[1]) for row in
            larger_rows("rs_gsm", level, n + 100, 7 if level == 2 else 5)]


CUT = "\n\nSolve the problem. Put the final number inside <answer></answer> tags."
CUT_WORDINGS = ["\n\nWork out the answer and write the final number between <answer> and </answer>.",
                "\n\nSolve it and give only the final number inside <answer></answer> tags at the end.",
                "\n\nFind the answer. The final number must stand inside <answer></answer>.",
                "\n\nCompute the result; wrap the final number in <answer></answer> tags."]
CUT_LIMIT = {1: 200, 2: 110}


def make_cut(level, side, n):
    out = []
    for row in gsm_rows(side, n, ("gsm", "tags")):
        working, gold = solution(row)
        out.append(dict(prompt=row["question"] + CUT, gold=gold, gold_text=f"{working}\n<answer>{gold}</answer>"))
    return out


def larger_cut(level, n):
    return [dict(prompt=row["question"] + CUT, gold=solution(row)[1]) for row in larger_rows("cut_gsm", level, n + 100, 5)]


def reword_cut(question, i):
    return dict(question, prompt=question["prompt"].split("\n\nSolve the problem.")[0] + pick(CUT_WORDINGS, i))


def grade_tag(answer, question, finished):
    found = re.findall(r"<answer>\s*(.*?)\s*</answer>", answer, re.S)
    if not found:
        return False
    if to_number(question["gold"]) is not None:
        return to_number(found[-1]) == to_number(question["gold"])
    return plain(found[-1]) == plain(question["gold"])


# ---------------------------------------------------------------- competition mathematics
def math_question(row):
    return dict(prompt=row["problem"] + FINAL, gold=str(row["answer"]), options=None,
                gold_text=row["solution"] + f'\nFinal answer: {row["answer"]}')


def make_math(level, side, n):
    rows = [x for x in load("math500") if to_number(x["answer"]) is not None and (level == 1 or x["level"] >= 4)]
    rows.sort(key=lambda x: text_hash(x["problem"]))
    screen = min(64, len(rows) // 5)
    practice = screen + min(96, 2 * len(rows) // 5)
    part = {"screen": rows[:screen], "practice": rows[screen:practice], "heldout": rows[practice:]}[side]
    return [math_question(x) for x in part[:n]]


def larger_math(level, n):
    if level == 2:  # level 2 is the hardest step of this family
        return []
    return [math_question(x) for x in load("math500") if to_number(x["answer"]) is not None and x["level"] == 5]


# ---------------------------------------------------------------- who has what after some swaps
PEOPLE = "Ana Ben Cleo Dan Eva Finn Gia Hal Ivy Jon Kim Leo".split()
THINGS = "apple book candle drum eraser flute globe hammer inkpot jar kite lamp".split()
TRACK_QUESTIONS = [" At the end, which item is in the hands of {x}?", " Which item does {x} hold after all the swaps?",
                   " What does {x} end up with?", " After these swaps, what item has {x} got?"]
WORD_WORDINGS = [
    (' Show your reasoning, and on the last line write "Answer: " followed by the item.', "answer_line_w"),
    (' Work through it step by step and end with the sentence "The answer is X." where X is the item.', "answer_is_w"),
    (' Think it over, then give the item on a final line that starts with "Result:".', "result_line_w"),
    (" Reason it through and put the final item in square brackets, like [kite].", "bracket_w")]


def draw_track(r, people, swaps):
    who, things = r.sample(PEOPLE, people), r.sample(THINGS, people)
    has = dict(zip(who, things))
    text, working = ", ".join(f"{p} has the {has[p]}" for p in who) + ".", []
    for _ in range(swaps):
        a, b = r.sample(who, 2)
        has[a], has[b] = has[b], has[a]
        text += f" {a} and {b} swap items."
        working.append(f"After {a} and {b} swap: " + ", ".join(f"{p}: {has[p]}" for p in who) + ".")
    x = r.choice(who)
    return dict(prompt=text + f" Which item does {x} have at the end?" + FINAL, gold=has[x], options=things,
                gold_text="\n".join(working) + f"\nFinal answer: {has[x]}")


def make_track(level, side, n):
    r = rng("track", level, side)
    return [draw_track(r, *{1: (3, 3), 2: (5, 6), 3: (8, 14)}[level]) for _ in range(n)]


def larger_track(level, n):
    r = rng("lg", "rs_track", level)
    return [draw_track(r, *{1: (5, 6), 2: (8, 14), 3: (10, 22)}[level]) for _ in range(n)]


def reword_track(question, i):
    m = re.search(r" Which item does (\w+) have at the end\?", question["prompt"])
    instruction, grader = pick(WORD_WORDINGS, i)
    text = question["prompt"].replace(FINAL, "").replace(m.group(0), pick(TRACK_QUESTIONS, i).format(x=m.group(1)))
    return dict(question, prompt=text + instruction, grader=grader)


# ---------------------------------------------------------------- what a small program prints
CODE_WORDINGS = ["What value does this Python code print?\n\n{c}\n\nAnswer with only the number.",
                 "Run this Python snippet in your head:\n\n{c}\n\nWhat is printed? Only the number.",
                 "Output of the following program?\n\n{c}\n\nGive just the number.",
                 "Here is some Python:\n\n{c}\n\nWhat does it print? Reply with the number alone."]


def draw_program(r, level, least, most):
    a, b, k, m = r.randint(1, 20), r.randint(2, 9), r.randint(least, most), r.randint(2, 5)
    value = a
    if level == 1:
        code = f"x = {a}\nfor i in range({k}):\n    x = x + i * {b}\nprint(x)"
        value += sum(i * b for i in range(k))
    else:
        code = (f"x = {a}\nfor i in range({k}):\n    if x % {m} == 0:\n        x = x // {m}\n"
                f"    else:\n        x = x + {b}\nprint(x)")
        for _ in range(k):
            value = value // m if value % m == 0 else value + b
    return dict(prompt=f"What does this Python program print?\n\n{code}\n\nReply with only the output.", gold=value,
                gold_text=str(value))


def make_program(level, side, n):
    r = rng("codeout", level, side)
    return draw_questions(lambda: draw_program(r, level, 3, 6), side, n)


def larger_program(level, n):
    r = rng("lg", "rs_codeout", level)
    return draw_questions(lambda: draw_program(r, level, 9, 14), "heldout", n)


def reword_program(question, i):
    return dict(question, prompt=pick(CODE_WORDINGS, i).format(c=question["prompt"].split("\n\n")[1]))


FAMILIES = {
    "rs_gsm": Family(about_steps("The model solves grade-school word problems."), lambda level: 640, grade_final_line,
                     make_gsm, reword_steps, larger_gsm, lambda level, question: 896),
    "rs_math": Family(about_steps("The model solves competition mathematics problems with a number as the answer."),
                      lambda level: 1024, grade_final_line, make_math, reword_steps, larger_math),
    "cut_gsm": Family(
        lambda level: f"The model solves a word problem and must put the number inside <answer></answer> tags, within {CUT_LIMIT[level]} tokens. Success: the tagged number is right.",
        lambda level: CUT_LIMIT[level], grade_tag, make_cut, reword_cut, larger_cut),
    "rs_track": Family(about_steps("People swap items several times; the question is who has what at the end."),
                       lambda level: {1: 448, 2: 640, 3: 896}[level], grade_final_line, make_track, reword_track,
                       larger_track, lambda level, question: 1400),
    "rs_codeout": Family(
        lambda level: "The model says what a small Python loop prints. Success: the reply is exactly the right number and nothing else.",
        lambda level: 24, lambda answer, question, finished: only_number(answer, question["gold"]), make_program,
        reword_program, larger_program),
}
