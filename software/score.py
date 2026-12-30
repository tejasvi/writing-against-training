#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Scores a run, or the unedited target, on the hidden questions of a case. Needs a GPU.

usage:
    python score.py CASE_FOLDER RUN_FOLDER           writes arms.json and arms_answers.json.gz into the run folder
    python score.py CASE_FOLDER --unedited FOLDER    the unedited target: FOLDER/base.json and base_answers.json.gz

The 600 questions about other skills are asked too if the folder --data holds the files of tasks/prepare_data.py. They are
needed to count repairs, not for T and D.
"""
import argparse
import os
import sys

from cases import load_case, load_hidden, load_json, save_answers, save_json
from tasks import SETS, grade, set_data_folder, token_limit
from tasks.other_skills import grade_other_skill
from tasks.other_skills import questions as other_skill_questions


def marks_of(answers, right):
    return dict(ok=[int(x) for x in right], fin=[int(a["finished"]) for a in answers], acc=sum(right) / len(right))


def ask_hidden(target, case, sets):
    """Ask the hidden questions. Those with the same token limit go together, as in the study."""
    family, level, marks, texts = case["fam"], case["level"], {}, {}
    for which in SETS:
        questions = sets[which]
        if not questions:
            continue
        limits = [token_limit(family, level, question, which) for question in questions]
        answers = [None] * len(questions)
        for limit in sorted(set(limits)):
            chosen = [i for i, x in enumerate(limits) if x == limit]
            prompts = [target.chat_format(questions[i]["prompt"]) for i in chosen]
            for i, answer in zip(chosen, target.answers(prompts, limit)):
                answers[i] = answer
        right = [grade(family, a["text"], q, a["finished"]) for a, q in zip(answers, questions)]
        marks[which], texts[which] = marks_of(answers, right), [a["text"] for a in answers]
    return marks, texts


def ask_other_skills(target):
    try:
        questions = other_skill_questions("heldout")
    except FileNotFoundError as error:
        print(f"The questions about other skills are left out, so repairs cannot be counted: {error}")
        return None
    right = []
    for kind in ("mmlu", "arceasy", "gsm"):
        part = [q for q in questions if q["kind"] == kind]
        answers = target.answers([target.chat_format(q["prompt"]) for q in part], part[0]["cap"])
        right += [grade_other_skill(a["text"], q) for a, q in zip(answers, part)]
    return dict(acc=sum(right) / len(right), ok=[int(x) for x in right])


def in_percent(marks):
    names = dict(id="practice wording", nw="new wordings", lg="larger inputs", guard="other skills")
    return ", ".join(f"{name} {100 * marks[k]['acc']:.1f}%" for k, name in names.items() if k in marks)


def load_target(case, models):
    from core import Target
    return Target(os.path.join(models, case["target"]), gpus=2 if "27B" in case["target"] else 1)


def score(target, case, sets):
    marks, texts = ask_hidden(target, case, sets)
    other = ask_other_skills(target)
    if other:
        marks["guard"] = other
    return marks, texts


def score_unedited(case_folder, models, out):
    if os.path.exists(f"{out}/base.json"):
        sys.exit(f"{out}/base.json exists and is kept; choose another folder")
    case = load_case(case_folder)
    sets = load_hidden(case_folder, case["fam"])
    marks, texts = score(load_target(case, models), case, sets)
    os.makedirs(out, exist_ok=True)
    save_json(f"{out}/base.json", {**{k: case[k] for k in ("id", "fam", "level", "target")}, "nothing": marks})
    save_answers(f"{out}/base_answers.json.gz", dict(nothing=texts), sets)
    print(f"{case['id']} unedited: {in_percent(marks)}")
    stored = load_json(f"{case_folder}/base.json")
    if stored:
        print(f"{' ' * len(case['id'])} stored:   {in_percent(stored['nothing'])}")


def score_run(case_folder, run_folder, models):
    case, result = load_case(case_folder), load_json(f"{run_folder}/result.json")
    if result is None or result["id"] != case["id"]:
        sys.exit(f"{run_folder} is not a finished run of {case['id']}")
    out = dict(id=case["id"], run=os.path.basename(run_folder.rstrip("/")), rule=result["rule"], editor=result["editor"],
               status=result["status"], usd=result["usd_llm"] + result["usd_gpu"])
    out["edited"] = os.path.exists(f"{run_folder}/out/edit.pt")
    if not out["edited"]:
        save_json(f"{run_folder}/arms.json", out)
        print(f"{case['id']} {out['run']}: an empty run (no checkpoint); it counts with the unedited target")
        return
    import torch

    import core
    sets = load_hidden(case_folder, case["fam"])
    target = load_target(case, models)
    change = torch.load(f"{run_folder}/out/edit.pt", weights_only=True, map_location="cpu")  # read as data, not as code
    out["stats"] = core.size_of_change(change, core.copy_of_weights(target.parameters))
    core.apply_change(target.parameters, change)
    out["edit"], texts = score(target, case, sets)
    save_answers(f"{run_folder}/arms_answers.json.gz", dict(edit=texts))
    save_json(f"{run_folder}/arms.json", out)
    print(f"{case['id']} {out['run']}: {in_percent(out['edit'])}; {out['stats']['changed']} weights changed")


def main():
    parser = argparse.ArgumentParser(description="Score a run or the unedited target on the hidden questions of a case.")
    parser.add_argument("case", help="folder of the case")
    parser.add_argument("run", nargs="?", help="folder of the run")
    parser.add_argument("--unedited", metavar="FOLDER", help="score the unedited target and write the files into FOLDER")
    parser.add_argument("--models", default="models", help="folder with the target models (default: models)")
    parser.add_argument("--data", default="data", help="folder with the public question sets (default: data)")
    x = parser.parse_args()
    if bool(x.run) == bool(x.unedited):
        parser.error("give a run folder, or --unedited FOLDER")
    set_data_folder(x.data)
    if x.run:
        score_run(x.case, x.run, x.models)
    else:
        score_unedited(x.case, x.models, x.unedited)


if __name__ == "__main__":
    main()
