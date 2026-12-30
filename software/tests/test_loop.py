# SPDX-License-Identifier: Apache-2.0
"""The loop of run_agent.py with a stand-in for the session: limits, minimum effort, reminders, and what is written down."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import run_agent  # noqa: E402
from agents import Agent, Call, Options, Reply  # noqa: E402

CASE = dict(id="test", target="none", fam="ar_sum", level=1, texts=["a"], guard=[],
            practice=[dict(prompt="What is 100 + 200 + 300? Reply with only the number.", gold=600)],
            base=[dict(text="500", finished=True, strict=False)])


class FakeSession:
    """Answers every call at once. A call with the word 'die' ends the session."""
    guard_before = 0.5

    def __init__(self, run_folder, model_folder, case):
        self.checkpoints = []

    def run(self, code):
        if "die" in code:
            raise run_agent.SessionEnded("the session ended: device-side assert")
        return dict(out=f"ran {code}", sec=36.0, mem=1.0)

    def close(self):
        pass


class Planned(Agent):
    """Replies from a list: a str is code, None a reply without a call, a Reply stands for itself, 'finish' ends."""

    def __init__(self, plan):
        self.plan, self.seen = list(plan), []

    def start(self, system, first_message, tools):
        self.seen.append(("system", system))
        self.seen.append(("user", first_message))

    def reply(self):
        step = self.plan.pop(0) if self.plan else "finish"
        if isinstance(step, Reply):
            return step
        if step is None:
            return Reply([], "end", 0.01)
        call = Call("1", "finish", dict(note="done")) if step == "finish" else Call("1", "python", dict(code=step))
        return Reply([call], "tools", 0.01)

    def add_results(self, results):
        self.seen += [("result", r.text, r.is_error) for r in results]

    def add_text(self, text):
        self.seen.append(("text", text))


class Loop(unittest.TestCase):
    def run_plan(self, plan, **limits):
        agent = Planned(plan)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(run_agent, "Session", FakeSession), \
                mock.patch.object(run_agent, "prepare_folder", lambda *a: None), contextlib.redirect_stdout(io.StringIO()):
            limits = dict(run_agent.ONE_GPU, min_calls=12, **limits)
            result = run_agent.run(CASE, folder, "", "write", agent, "planned", Options(), limits, 1)
            with open(f"{folder}/transcript.jsonl") as f:
                transcript = [json.loads(line) for line in f]
        return result, agent.seen, transcript

    def test_minimum_effort(self):
        result, seen, _ = self.run_plan(["x"] * 3 + ["finish"] + ["x"] * 9)
        self.assertEqual((result["status"], result["python_calls"], result["note"]), ("finished", 12, "done"))
        refused = [s for s in seen if s[0] == "result" and s[2]]
        self.assertEqual(len(refused), 1)
        self.assertTrue(refused[0][1].startswith("Not yet: you may finish only after at least 12 python calls or after spending 25% of the budget (so far 3 calls, $0.1"))

    def test_budget(self):
        result, seen, _ = self.run_plan(["x"] * 200, budget=0.30)
        self.assertEqual(result["status"], "budget used up")
        self.assertGreaterEqual(result["usd_llm"] + result["usd_gpu"], 0.30)
        self.assertIn("Most of the budget is used", seen[-1][1])
        self.assertAlmostEqual(result["usd_gpu"], result["python_calls"] * 36 * 2.204 / 3600, places=3)

    def test_number_of_replies(self):
        result, _, _ = self.run_plan(["x"] * 200, budget=1000)
        self.assertEqual((result["status"], result["turns"]), ("turn limit", 120))

    def test_time(self):
        self.assertEqual(self.run_plan(["x"] * 200, minutes=0)[0]["status"], "time limit")

    def test_safety_filter(self):
        result, _, _ = self.run_plan(["x", Reply([], "safety", 0.01), "x"])
        self.assertEqual((result["status"], result["python_calls"]), ("stopped by a safety filter", 1))

    def test_reply_without_call(self):
        result, seen, _ = self.run_plan(["x"] * 12 + [None, None])
        self.assertEqual(result["status"], "ended without finish")
        self.assertIn(("text", "Go on with a python call, or call finish."), seen)

    def test_cut_reply(self):
        cut = Reply([Call("1", "python", dict(code="x"))], "cut", 0.01)
        result, seen, _ = self.run_plan([cut] + ["x"] * 12)
        self.assertEqual(result["python_calls"], 12)
        self.assertIn("cut off", seen[2][1])

    def test_new_session_after_a_crash(self):
        result, seen, transcript = self.run_plan(["die"] + ["x"] * 11)
        self.assertEqual((result["status"], result["restarts"]), ("finished", 1))
        self.assertIn("A new session was started", seen[2][1])
        self.assertIn("restart", [line["kind"] for line in transcript])
        self.assertTrue(self.run_plan(["die"] * 4)[0]["status"].startswith("error"))

    def test_transcript(self):
        _, seen, transcript = self.run_plan(["x"] * 12)
        self.assertEqual(transcript[0]["system"], seen[0][1])
        self.assertIn("The model succeeds on 0 of the 1 practice items (0%).", transcript[0]["user"])
        self.assertIn("- WRITE rule: no gradients", transcript[0]["system"])
        self.assertEqual([line["kind"] for line in transcript], ["start"] + ["reply", "tool"] * 12 + ["reply", "end"])


if __name__ == "__main__":
    unittest.main()
