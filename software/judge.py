#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The judge of free text. In three families (loop_list, wr_exact, wr_same) an answer that keeps the form rules counts only
if a judge model also calls it sensible.

usage: python judge.py CASE_FOLDER FOLDER        FOLDER = a scored run, or the folder of score.py --unedited

Writes sense_arms.json (or sense_base.json): for every answer that passed the graders 1 (yes) or 0 (no). The paper used
claude-haiku-5-5 as judge. Needs a key in ANTHROPIC_API_KEY, or --vertex-project.
"""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor

from cases import load_answers, load_case, load_hidden, load_json, save_json
from tasks import FAMILIES

SYSTEM = "You check answers of a small language model. Reply with one word: yes or no."
QUESTION = "Instruction given to the model:\n{p}\n\nThe model's reply:\n{r}\n\nIs the reply a sensible answer in real, readable English that does what the instruction asks? Ignore exact counting rules (number of words or items); they are checked elsewhere. Answer yes or no."
QUESTION_LIST = "Instruction given to the model:\n{p}\n\nThe model's reply:\n{r}\n\nIs every line of the reply a real, existing example of what was asked for (no invented words, no lines that are not examples)? Ignore how many lines there are; that is checked elsewhere. Answer yes or no."


def ask(client, model, text):
    """1 for yes, 0 for no. A reply that is neither is asked again twice and then counts as no."""
    for _ in range(3):
        reply = client.messages.create(
            model=model, max_tokens=1500, system=SYSTEM, messages=[dict(role="user", content=text)],
            thinking={"type": "adaptive"}, output_config={"effort": "low"})
        word = "".join(b.text for b in reply.content if b.type == "text").strip().lower().strip("*.\"' ")
        if word.startswith(("yes", "no")):
            return int(word.startswith("yes"))
    return 0


def judge(client, model, case_folder, folder, name, arm):
    """name: arms (a run) or base (the unedited target); arm: the entry of these files that holds the marks."""
    case, marks = load_case(case_folder), load_json(f"{folder}/{name}.json")
    if not marks or arm not in marks:
        return
    questions, answers = load_hidden(case_folder, case["fam"]), load_answers(f"{folder}/{name}_answers.json.gz")[arm]
    template = QUESTION_LIST if case["fam"] == "loop_list" else QUESTION
    passed = [(which, i) for which in answers for i, ok in enumerate(marks[arm][which]["ok"]) if ok]
    texts = [template.format(p=questions[which][i]["prompt"], r=answers[which][i][:3000]) for which, i in passed]
    with ThreadPoolExecutor(8) as pool:
        votes = list(pool.map(lambda text: ask(client, model, text), texts))
    sense = {}
    for (which, i), vote in zip(passed, votes):
        sense.setdefault(which, {})[str(i)] = vote
    save_json(f"{folder}/sense_{name}.json", dict(judge=model, n=len(votes), yes=sum(votes), sense={arm: sense}))
    print(f"{folder}: {len(votes)} answers judged, {sum(votes)} sensible")


def main():
    parser = argparse.ArgumentParser(description="Have the free text of a scored run judged.")
    parser.add_argument("case", help="folder of the case")
    parser.add_argument("folder", help="folder of a scored run, or of score.py --unedited")
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--vertex-project", help="use Claude through this Google Cloud project")
    x = parser.parse_args()
    family = load_case(x.case)["fam"]
    if not FAMILIES[family].judged:
        print(f"The family {family} needs no judge.")
        return
    import anthropic
    if x.vertex_project:
        client = anthropic.AnthropicVertex(project_id=x.vertex_project, region="global", max_retries=6)
    else:
        client = anthropic.Anthropic(max_retries=6)
    if not any(os.path.exists(f"{x.folder}/{name}.json") for name in ("arms", "base")):
        parser.error(f"{x.folder} has no scores yet: run score.py first")
    judge(client, x.model, x.case, x.folder, "arms", "edit")
    judge(client, x.model, x.case, x.folder, "base", "nothing")


if __name__ == "__main__":
    main()
