# SPDX-License-Identifier: Apache-2.0
"""The generators, and (if the data set is there) the released questions, marks and prompts.

Set CASES to the folder "files" of the data set for the second part:  CASES=dataset/files python -m unittest
"""
import glob
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import run_agent  # noqa: E402
import tasks  # noqa: E402
from cases import load_answers, load_case, load_hidden, load_json  # noqa: E402
from tests.test_graders import FROM_PUBLIC_SETS  # noqa: E402

CASES = os.environ.get("CASES", "")
OWN = sorted(set(tasks.FAMILIES) - FROM_PUBLIC_SETS)  # families whose questions are made by a program


class Generators(unittest.TestCase):
    def tearDown(self):
        tasks.set_seed(None)

    def levels(self):
        for family in OWN:
            for level in range(1, tasks.LEVELS.get(family, 1) + 1):
                yield family, level

    def test_sets(self):
        for family, level in self.levels():
            practice = {q["prompt"] for q in tasks.practice_questions(family, level)}
            sets = tasks.hidden_questions(family, level)
            self.assertGreaterEqual(len(practice), 20, family)
            self.assertEqual(len(sets["id"]), len(sets["nw"]))
            for which, questions in sets.items():
                self.assertFalse(practice & {q["prompt"] for q in questions}, (family, which))
                for question in questions:
                    self.assertGreater(tasks.token_limit(family, level, question, which), 0)
            self.assertFalse({q["prompt"] for q in sets["id"]} & {q["prompt"] for q in sets["nw"]}, family)

    def test_seed(self):
        for family, level in self.levels():
            tasks.set_seed(None)
            study = [q["prompt"] for q in tasks.practice_questions(family, level)]
            self.assertEqual(study, [q["prompt"] for q in tasks.practice_questions(family, level)])
            tasks.set_seed(7)
            self.assertNotEqual(study, [q["prompt"] for q in tasks.practice_questions(family, level)])


@unittest.skipUnless(CASES, "set CASES to the folder files of the data set")
class Released(unittest.TestCase):
    def cases(self):
        for path in sorted(glob.glob(f"{CASES}/*/failure.json")):
            folder = os.path.dirname(path)
            case = load_case(folder)
            yield folder, case, load_hidden(folder, case["fam"])

    def test_generators_make_the_released_questions(self):
        for folder, case, sets in self.cases():
            if case["fam"] in FROM_PUBLIC_SETS:
                continue
            made = tasks.hidden_questions(case["fam"], case["level"])
            made["practice"], sets["practice"] = tasks.practice_questions(case["fam"], case["level"]), case["practice"]
            for which in made:
                new, released = ([(q["prompt"], str(q["gold"])) for q in x[which]] for x in (made, sets))
                self.assertEqual(new, released, (folder, which))

    def test_prompts_are_those_of_the_released_runs(self):
        for path in sorted(glob.glob(f"{CASES}/*/*/transcript.jsonl")):
            run_folder = os.path.dirname(path)
            with open(path, encoding="utf-8") as f:
                stored = json.loads(f.readline())
            case = load_case(os.path.dirname(run_folder))
            limits = dict(run_agent.TWO_GPUS if "27B" in case["target"] else run_agent.ONE_GPU, min_calls=run_agent.MIN_CALLS)
            if os.path.basename(run_folder).startswith("writeX2"):  # the budget probe had other limits
                limits.update(budget=stored["limits"]["budget"], minutes=stored["limits"]["minutes"])
            self.assertEqual(run_agent.system_prompt(stored["rule"], limits), stored["system"], path)
            self.assertEqual(run_agent.first_message(case, limits["budget"]), stored["user"], path)

    def test_graders_give_the_released_marks(self):
        for folder, case, sets in self.cases():
            files = [(f"{folder}/base", "nothing")]
            files += [(path[:-len(".json")], "edit") for path in glob.glob(f"{folder}/*/arms.json")]
            for path, arm in files:
                if not os.path.exists(path + "_answers.json.gz"):
                    continue
                marks, answers = load_json(path + ".json")[arm], load_answers(path + "_answers.json.gz")[arm]
                for which in answers:
                    together = zip(answers[which], sets[which], marks[which]["fin"])
                    now = [int(tasks.grade(case["fam"], answer, question, bool(f))) for answer, question, f in together]
                    self.assertEqual(now, marks[which]["ok"], (path, which))


if __name__ == "__main__":
    unittest.main()
