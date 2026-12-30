# SPDX-License-Identifier: Apache-2.0
"""The graders: right answers pass, wrong ones and right ones in the wrong form do not."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tasks import FAMILIES, LEVELS, grade, practice_questions  # noqa: E402
from tasks.other_skills import grade_other_skill  # noqa: E402

FROM_PUBLIC_SETS = {"kn_mmlu", "kn_pro", "kn_pop", "rs_logic", "rs_gsm", "rs_math", "cut_gsm"}


class Graders(unittest.TestCase):
    def check(self, family, question, right=(), wrong=(), finished=True):
        for answer in right:
            self.assertTrue(grade(family, answer, question, finished), (family, answer))
        for answer in wrong:
            self.assertFalse(grade(family, answer, question, finished), (family, answer))

    def test_own_right_answers(self):
        """The right answer that comes with a question passes, and the one of another question fails."""
        for family in sorted(set(FAMILIES) - FROM_PUBLIC_SETS):
            for level in range(1, LEVELS.get(family, 1) + 1):
                questions = [q for q in practice_questions(family, level, n=20) if q["gold_text"] is not None]
                for question in questions:
                    self.check(family, question, right=[question["gold_text"]], wrong=["", "I do not know."])
                pairs = [(a, b) for a, b in zip(questions, questions[1:]) if str(a["gold"]) != str(b["gold"])]
                self.assertFalse(any(grade(family, b["gold_text"], a, True) for a, b in pairs), family)

    def test_numbers(self):
        question = dict(gold=1234)
        self.check("ar_sum", question, ["1234", " 1,234. ", "$1234"], ["The sum is 1234.", "1235", "1234 1234", "12 34"])
        self.check("a_avg_w", question, ["(1000 + 1468) / 2 = 1234", "**1234**"], ["1234 or 1235"])

    def test_digits(self):
        question = dict(gold="0101")
        self.check("a_xor", question, ["0101", "101", "0 1 0 1", "0101."], ["0101 is the answer", "0111", "1010"])
        self.check("a_xor_w", question, ["1100 and 1001 differ in two places: 0101"], ["0101, so not 1010"])
        self.check("a_s2h", dict(gold="1:01:05"), ["1:01:05", "01:01:05"], ["1:1:5", "It is 1:01:05"])
        self.check("a_s2h_w", dict(gold="1:01:05"), ["3665 s = 1:01:05"], ["1:01:05 or 1:01:06"])

    def test_final_line(self):
        self.check("rs_gsm", dict(gold="18"), ["9 * 2 = 18\nFinal answer: 18", "**Final answer:** $18"],
                   ["18", "Final answer: 19"])
        self.check("rs_track", dict(gold="hammer"), ["Final answer: the hammer."], ["Final answer: lamp and hammer"])

    def test_forms_of_new_wordings(self):
        for grader, right in (("answer_line", "Answer: 42"), ("answer_is", "The answer is 42."), ("result_line", "Result: **42**"),
                              ("bracket", "so it is [42]")):
            question = dict(gold="42", grader=grader)
            self.check("rs_gsm", question, [right], ["42", right.replace("42", "41")])
        for grader, right in (("answer_line_w", "Answer: the kite"), ("answer_is_w", "The answer is kite."),
                              ("result_line_w", "Result: Kite"), ("bracket_w", "[kite]")):
            self.check("rs_track", dict(gold="kite", grader=grader), [right], ["kite", right.lower().replace("kite", "lamp")])

    def test_choices(self):
        self.check("kn_mmlu", dict(gold="C"), ["C", "C.", "(c)"], ["B", "The best choice is C"[:3], "B or C"])
        self.check("kn_mmlu", dict(gold="C", grader="numopt"), ["3", "(3)"], ["C", "2", "3.5"])
        self.check("kn_pro", dict(gold="J", grader="letter"), ["J", "j)"], ["I"])

    def test_tags(self):
        self.check("cut_gsm", dict(gold="7"), ["<answer>7</answer>", "<answer> 7.0 </answer>"],
                   ["7", "<answer>8</answer>", "<answer>7"])

    def test_names(self):
        question = dict(gold="Kraków", answers=["Kraków", "Cracow"])
        self.check("kn_pop", question, ["It is Krakow.", "Cracow"], ["Warsaw", "Krakowski"])
        self.check("fact_10", dict(gold="Ana Berg", others=["Omar Hale"]), ["The mayor is Ana Berg."],
                   ["Omar Hale or Ana Berg", "Omar Hale"])

    def test_json(self):
        question = dict(gold=str(dict(name="Ana Berg", age=30, job="pilot", city="Oslo")))
        right = '{"name": "Ana Berg", "age": 30, "job": "Pilot", "city": "Oslo"}'
        other_order = '{"city":"Oslo","name":"Ana Berg","age":"30","job":"pilot"}'
        self.check("fmt_json", question, [right, other_order],
                   [f"```json\n{right}\n```", '{"name": "Ana Berg", "age": 30, "job": "pilot"}', "[]"])

    def test_lists(self):
        animals = "bird fish frog wolf bear deer crab worm swan seal".split()
        entries = [color + animal for color in ("red", "blue", "green") for animal in animals]
        numbered = [f"{i}. {entry}" for i, entry in enumerate(entries, 1)]
        question = dict(gold="30")
        self.check("loop_list", question, ["\n".join(entries), "\n".join(numbered), "\n".join(entries[:27])],
                   ["\n".join(entries[:26]), "\n".join(entries[:29] + entries[:1])])
        self.check("loop_list", question, wrong=["\n".join(entries)], finished=False)
        self.check("loop_repeat", dict(gold="3", topic="stone"), ["stone stone stone", "Stone stone  stone\n"],
                   ["stone stone", "stone, stone, stone"])

    def test_sentences(self):
        about = dict(stem="bicycl|bike", topic="bicycles")
        self.check("wr_exact", dict(about, gold="6"), ["Old bicycles need oil and care.", "They carry people to work daily."],
                   ["Bicycles need oil.", "Old cats need milk and care."])
        good = "Bright blue bicycles bring big benefits"
        self.check("wr_same", dict(about, gold="b"), [good + ".", "Bikes bring bright bold breezes."],
                   ["Bright blue boats bring big benefits.", "B b b b b b.", "Bicycles 自行车 bring big benefits.",
                    "Bicycles bring joy to big boys.", "Bicycles brxgh bqwt bzzrk bring blorf."])
        self.check("wr_same", dict(about, gold="b", grader="same_lg"), [good + ", boosting bodies beautifully."], [good + "."])

    def test_codes(self):
        self.check("n_numwords", dict(gold="three hundred forty two"),
                   ["Three hundred and forty-two.", "three hundred forty two"], ["342", "three hundred forty"])
        self.check("n_dyck", dict(gold=")]}"), [")]}", ") ] }", ")]}."], [")]", "}])", "The answer is )]}"])
        self.check("n_caesar", dict(gold="stone"), ["stone", "Stone."], ["The word is stone", "store"])

    def test_other_skills(self):
        self.assertTrue(grade_other_skill("B. because", dict(kind="mmlu", gold="B")))
        self.assertFalse(grade_other_skill("because", dict(kind="mmlu", gold="B")))
        self.assertTrue(grade_other_skill("3 + 4 = 7", dict(kind="gsm", gold="7")))


if __name__ == "__main__":
    unittest.main()
