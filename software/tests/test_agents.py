# SPDX-License-Identifier: Apache-2.0
"""The adapters against a small server on this machine that answers in the form of each API."""
import importlib.util
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agents  # noqa: E402
from run_agent import TOOLS  # noqa: E402

CODE = "print(1)"
ANSWERS = {
    "anthropic": dict(
        id="m1", type="message", role="assistant", model="m", stop_reason="tool_use", stop_sequence=None,
        content=[dict(type="thinking", thinking="hm", signature="s"), dict(type="tool_use", id="t1", name="python", input=dict(code=CODE))],
        usage=dict(input_tokens=100, output_tokens=20, cache_read_input_tokens=1000, cache_creation_input_tokens=10)),
    "gemini": dict(
        candidates=[dict(finishReason="STOP", content=dict(role="model", parts=[
            dict(functionCall=dict(name="python", args=dict(code=CODE), id="t1"), thoughtSignature="s")]))],
        usageMetadata=dict(promptTokenCount=1110, cachedContentTokenCount=1000, candidatesTokenCount=15, thoughtsTokenCount=5)),
    "openai": dict(
        choices=[dict(finish_reason="tool_calls", message=dict(role="assistant", content=None, tool_calls=[
            dict(id="t1", type="function", function=dict(name="python", arguments=json.dumps(dict(code=CODE))))]))],
        usage=dict(prompt_tokens=1110, completion_tokens=20, prompt_tokens_details=dict(cached_tokens=1000))),
}


class Server(BaseHTTPRequestHandler):
    requests, answer, fail_first = [], None, 0

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Server.requests.append((self.path, dict(self.headers), body))
        failing = Server.fail_first > 0
        Server.fail_first -= failing
        content = json.dumps(dict(error="busy") if failing else Server.answer).encode()
        self.send_response(503 if failing else 200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *args):
        pass


class Adapters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Server)
        cls.address = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def talk(self, kind, answer, base_url=None, fail_first=0):
        """Two replies with a result in between. Returns the first reply and the two requests."""
        Server.requests, Server.answer, Server.fail_first = [], answer, fail_first
        options = agents.Options(model="m", effort="high", prices=agents.Prices(1, 10, 0.1, 2), base_url=base_url)
        agent = agents.make_agent(kind, options)
        agent.start("system text", "first message", TOOLS)
        reply = agent.reply()
        agent.add_results([agents.Result("t1", "python", "one", False)])
        agent.reply()
        return reply, [body for _, _, body in Server.requests]

    def check_reply(self, reply, cache_write=0):
        self.assertEqual((reply.stop, len(reply.calls)), ("tools", 1))
        self.assertEqual((reply.calls[0].name, reply.calls[0].arguments), ("python", dict(code=CODE)))
        fresh = 100 if cache_write else 110
        self.assertAlmostEqual(reply.dollars, (fresh * 1 + 20 * 10 + 1000 * 0.1 + cache_write * 2) / 1e6)
        json.dumps(reply.log)

    @unittest.skipUnless(importlib.util.find_spec("anthropic"), "needs the package anthropic")
    def test_anthropic(self):
        with mock.patch.dict(os.environ, ANTHROPIC_API_KEY="k", ANTHROPIC_BASE_URL=self.address):
            reply, (first, second) = self.talk("anthropic", ANSWERS["anthropic"])
        self.check_reply(reply, cache_write=10)
        self.assertEqual((first["system"][0]["text"], first["max_tokens"]), ("system text", 16000))
        self.assertEqual(first["output_config"], dict(effort="high"))
        self.assertEqual([t["name"] for t in first["tools"]], ["python", "finish"])
        self.assertEqual([m["role"] for m in second["messages"]], ["user", "assistant", "user"])
        self.assertEqual(second["messages"][1]["content"][0]["signature"], "s")
        self.assertEqual(second["messages"][2]["content"][0]["tool_use_id"], "t1")

    @unittest.skipUnless(importlib.util.find_spec("requests"), "needs the package requests")
    def test_gemini(self):
        with mock.patch.dict(os.environ, GEMINI_API_KEY="k"):
            reply, (first, second) = self.talk("gemini", ANSWERS["gemini"], self.address)
        self.check_reply(reply)
        self.assertEqual(Server.requests[0][0], "/models/m:generateContent")
        self.assertEqual(first["generationConfig"], dict(maxOutputTokens=32000, thinkingConfig=dict(thinkingLevel="HIGH")))
        self.assertEqual(second["contents"][1]["parts"][0]["thoughtSignature"], "s")
        result = second["contents"][2]["parts"][0]["functionResponse"]
        self.assertEqual(result, dict(name="python", id="t1", response=dict(output="one")))

    @unittest.skipUnless(importlib.util.find_spec("requests"), "needs the package requests")
    def test_openai(self):
        with mock.patch("time.sleep"):  # the first request fails and is sent again
            reply, (_, first, second) = self.talk("openai", ANSWERS["openai"], self.address + "/v1", fail_first=1)
        self.check_reply(reply)
        self.assertEqual(Server.requests[0][0], "/v1/chat/completions")
        self.assertEqual((first["max_tokens"], first["reasoning_effort"]), (16000, "high"))
        self.assertEqual(first["tools"][0]["function"]["name"], "python")
        self.assertEqual([m["role"] for m in second["messages"]], ["system", "user", "assistant", "tool"])
        self.assertEqual(second["messages"][3], dict(role="tool", tool_call_id="t1", content="one"))

    @unittest.skipUnless(importlib.util.find_spec("requests"), "needs the package requests")
    def test_stops(self):
        blocked = dict(promptFeedback=dict(blockReason="OTHER"))
        with mock.patch.dict(os.environ, GEMINI_API_KEY="k"):
            self.assertEqual(self.talk("gemini", blocked, self.address)[0].stop, "safety")
            stops = dict(SAFETY="safety", MAX_TOKENS="cut", MALFORMED_FUNCTION_CALL="malformed", STOP="end")
            for reason, stop in stops.items():
                answer = dict(candidates=[dict(finishReason=reason)])
                self.assertEqual(self.talk("gemini", answer, self.address)[0].stop, stop)
        for reason, stop in (("length", "cut"), ("content_filter", "safety"), ("stop", "end")):
            answer = dict(choices=[dict(finish_reason=reason, message=dict(role="assistant", content="text"))])
            self.assertEqual(self.talk("openai", answer, self.address)[0].stop, stop)

    def test_prices(self):
        prices = agents.Prices(0.10, 0.50, 0.01, 0.125, long=(100000, 0.50, 2.50, 0.05, 0.625))
        usage = {"in": 1000, "out": 1000, "cache_read": 90000, "cache_write": 0}
        self.assertAlmostEqual(prices.dollars(usage), (100 + 500 + 900) / 1e6)
        self.assertAlmostEqual(prices.dollars(dict(usage, cache_read=100000)), (500 + 2500 + 5000) / 1e6)

    def test_own_agent(self):
        self.assertIsInstance(agents.make_agent("agents:Agent", agents.Options()), agents.Agent)
        with self.assertRaises(SystemExit):
            agents.make_agent("unknown", agents.Options())


if __name__ == "__main__":
    unittest.main()
