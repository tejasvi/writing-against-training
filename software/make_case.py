#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Makes a case with fresh questions, in the form of the data set. Needs a GPU, because the unedited target answers them.

usage:
    python make_case.py --family n_caesar --target Qwen3.5-0.8B --seed 7

Without --seed the questions of the paper come out. Without --level the rule of the paper chooses it: the easiest level at
which the unedited target gets at least half of 64 screening questions wrong. The folder --data must hold the files of
tasks/prepare_data.py.
"""
import argparse
import os
import sys

from cases import save_answers, save_json
from core import Target
from score import ask_hidden, ask_other_skills, in_percent
from tasks import FAMILIES, LEVELS, grade, hidden_questions, practice_questions, set_data_folder, set_seed
from tasks.other_skills import questions as other_skill_questions


def ask(target, family, level, questions):
    answers = target.answers([target.chat_format(q["prompt"]) for q in questions], FAMILIES[family].token_limit(level))
    return [dict(text=a["text"], finished=a["finished"], strict=grade(family, a["text"], q, a["finished"]))
            for a, q in zip(answers, questions)]


def choose_level(target, family):
    for level in range(1, LEVELS.get(family, 1) + 1):
        answers = ask(target, family, level, practice_questions(family, level, "screen", 64))
        right = sum(a["strict"] for a in answers)
        print(f"level {level}: {right} of {len(answers)} screening questions right")
        if 2 * right <= len(answers):
            return level
    sys.exit(f"the target gets more than half right at every level of {family}: this is no case")


def main():
    parser = argparse.ArgumentParser(description="Make a case with fresh questions.")
    parser.add_argument("--family", required=True, choices=sorted(FAMILIES), metavar="FAMILY", help=", ".join(sorted(FAMILIES)))
    parser.add_argument("--target", required=True, help="name of the target, a folder in --models")
    parser.add_argument("--level", type=int, help="step of difficulty (default: chosen by screening)")
    parser.add_argument("--seed", help="any text or number; a new one gives new questions")
    parser.add_argument("--name", help="name of the case (default: made from the other settings)")
    parser.add_argument("--models", default="models", help="folder with the target models (default: models)")
    parser.add_argument("--data", default="data", help="folder with the public question sets (default: data)")
    parser.add_argument("--out", default="cases", help="folder for the case (default: cases)")
    x = parser.parse_args()
    set_seed(x.seed)
    set_data_folder(x.data)
    target = Target(os.path.join(x.models, x.target), gpus=2 if "27B" in x.target else 1)
    level = x.level or choose_level(target, x.family)
    name = x.name or f"{x.target}_{x.family}_L{level}" + (f"_seed{x.seed}" if x.seed else "")
    folder = os.path.join(x.out, name)
    if os.path.exists(folder):
        sys.exit(f"{folder} exists")

    practice, sets = practice_questions(x.family, level), hidden_questions(x.family, level)
    set_seed(None)  # the questions about other skills are the same for all cases, as score.py asks them
    base = ask(target, x.family, level, practice)
    guard = [dict(q, text=target.chat_format(q["prompt"])) for q in other_skill_questions("practice")]
    case = dict(id=name, target=x.target, fam=x.family, level=level, practice=practice,
                texts=[target.chat_format(q["prompt"]) for q in practice], base=base, guard=guard)
    marks, texts = ask_hidden(target, case, sets)
    marks["guard"] = ask_other_skills(target)
    os.makedirs(folder)
    save_json(f"{folder}/failure.json", case)
    save_json(f"{folder}/base.json", dict(id=name, fam=x.family, level=level, target=x.target, nothing=marks))
    save_answers(f"{folder}/base_answers.json.gz", dict(nothing=texts), sets)
    right = sum(a["strict"] for a in base)
    print(f"{folder}: the unedited target gets {right} of {len(base)} practice questions right; {in_percent(marks)}")
    if FAMILIES[x.family].judged:
        print(f"Free text: run  python judge.py {folder} {folder}  before you count anything.")


if __name__ == "__main__":
    main()
