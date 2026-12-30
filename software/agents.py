# SPDX-License-Identifier: Apache-2.0
"""The agents that can be tested: a small interface, adapters for three kinds of model API, and a scripted agent.

An own agent is a class with the four methods of `Agent`; run_agent.py finds it by --agent my_file:MyClass.
"""
import importlib
import json
import os
import re
import time
from dataclasses import dataclass, field


@dataclass
class Call:
    """One call of a tool. arguments is a dict ({} if the model sent something that is not one)."""
    id: str
    name: str
    arguments: dict


@dataclass
class Result:
    """What a call returned."""
    call_id: str
    name: str
    text: str
    is_error: bool = False


@dataclass
class Reply:
    """One reply of the model.

    stop: 'tools' (it calls tools), 'end' (it does not), 'cut' (the reply hit its length limit),
    'malformed' (a call that the API could not read), 'safety' (a safety filter stopped it; the run ends).
    """
    calls: list
    stop: str
    dollars: float = 0.0
    usage: dict = field(default_factory=dict)
    log: list = field(default_factory=list)  # goes into the transcript
    raw_stop: str = ""  # the word that the API used


@dataclass
class Prices:
    """US dollars per million tokens. Reasoning tokens count as output."""
    input: float
    output: float
    cache_read: float
    cache_write: float
    long: tuple = None  # (limit, input, output, cache_read, cache_write) for requests with more input tokens than limit

    def dollars(self, usage):
        prices = (self.input, self.output, self.cache_read, self.cache_write)
        if self.long and usage["in"] + usage["cache_read"] + usage["cache_write"] > self.long[0]:
            prices = self.long[1:]
        tokens = (usage["in"], usage["out"], usage["cache_read"], usage["cache_write"])
        return sum(price * n for price, n in zip(prices, tokens)) / 1e6


@dataclass
class Options:
    """What run_agent.py was told about the agent."""
    model: str = None
    effort: str = None  # how much the model thinks: low, medium, high ...; None = the default of the model
    prices: Prices = None
    base_url: str = None
    vertex_project: str = None
    script: str = None


class Agent:
    """One conversation with a model."""

    def __init__(self, options):
        self.options = options

    def start(self, system, first_message, tools):
        """tools: list of dicts with name, description and parameters (a JSON schema)."""
        raise NotImplementedError

    def reply(self):
        """Ask the model for its next reply and return a Reply."""
        raise NotImplementedError

    def add_results(self, results):
        """Add the results (list of Result) of the calls of the last reply."""
        raise NotImplementedError

    def add_text(self, text):
        """Add a message of the harness, for example a reminder."""
        raise NotImplementedError


# ---------------------------------------------------------------- Anthropic API
class Anthropic(Agent):
    """Claude models. Needs the package anthropic and a key in ANTHROPIC_API_KEY (or --vertex-project)."""
    MAX_TOKENS = 16000
    STOPS = {"refusal": "safety", "max_tokens": "cut", "tool_use": "tools"}

    def start(self, system, first_message, tools):
        import anthropic
        if self.options.vertex_project:
            self.client = anthropic.AnthropicVertex(
                project_id=self.options.vertex_project, region="global", max_retries=6, timeout=900)
        else:
            self.client = anthropic.Anthropic(max_retries=6, timeout=900)
        self.system = [dict(type="text", text=system, cache_control={"type": "ephemeral"})]
        self.tools = [dict(name=t["name"], description=t["description"], input_schema=t["parameters"]) for t in tools]
        self.messages = [dict(role="user", content=first_message)]

    def with_cache_marks(self):
        """The messages, with a mark for the prompt cache at the end of the last three messages of the user."""
        marked = [i for i, m in enumerate(self.messages) if m["role"] == "user"][-3:]
        out = []
        for i, message in enumerate(self.messages):
            content = message["content"]
            if i in marked:
                content = [dict(type="text", text=content)] if isinstance(content, str) else [dict(b) for b in content]
                content[-1]["cache_control"] = {"type": "ephemeral"}
            out.append(dict(role=message["role"], content=content))
        return out

    def reply(self):
        effort = dict(output_config={"effort": self.options.effort}) if self.options.effort else {}
        r = self.client.messages.create(
            model=self.options.model, max_tokens=self.MAX_TOKENS, system=self.system, tools=self.tools,
            messages=self.with_cache_marks(), thinking={"type": "adaptive", "display": "summarized"}, **effort)
        self.messages.append(dict(role="assistant", content=r.content))
        usage = dict(
            cache_read=r.usage.cache_read_input_tokens or 0, cache_write=r.usage.cache_creation_input_tokens or 0,
            out=r.usage.output_tokens)
        usage["in"] = r.usage.input_tokens
        calls = [Call(b.id, b.name, b.input if isinstance(b.input, dict) else {}) for b in r.content if b.type == "tool_use"]
        return Reply(
            calls=calls, stop=self.STOPS.get(r.stop_reason, "end"), dollars=self.options.prices.dollars(usage), usage=usage,
            log=[b.model_dump(exclude_none=True, exclude={"signature"}) for b in r.content], raw_stop=r.stop_reason)

    def add_results(self, results):
        blocks = []
        for r in results:
            block = dict(type="tool_result", tool_use_id=r.call_id, content=r.text)
            blocks.append(dict(block, is_error=True) if r.is_error else block)
        self.messages.append(dict(role="user", content=blocks))

    def add_text(self, text):
        self.messages.append(dict(role="user", content=text))


# ---------------------------------------------------------------- plain HTTP, for the other two
def post(url, headers, body, tries=8):
    """Send a JSON request. Tried again only after 429, 5xx and network errors."""
    import requests
    problem = None
    for k in range(tries):
        try:
            r = requests.post(url, headers=headers() if callable(headers) else headers, json=body, timeout=900)
            if r.status_code == 200:
                return r.json()
            problem = f"HTTP {r.status_code}: {r.text[:300]}"
            if r.status_code not in (429, 500, 502, 503, 504):
                raise RuntimeError(problem)
        except (requests.ConnectionError, requests.Timeout) as error:
            problem = str(error)[:300]
        if k + 1 < tries:
            time.sleep(min(60, 4 * 2 ** k))
    raise RuntimeError(f"the model API did not answer: {problem}")


class Gemini(Agent):
    """Gemini models over REST. Needs a key in GEMINI_API_KEY (or --vertex-project)."""
    MAX_TOKENS = 32000
    SAFETY = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "IMAGE_SAFETY"}

    def start(self, system, first_message, tools):
        self.body = dict(
            systemInstruction=dict(parts=[dict(text=system)]), generationConfig=dict(maxOutputTokens=self.MAX_TOKENS),
            tools=[dict(functionDeclarations=tools)])
        if self.options.effort:
            self.body["generationConfig"]["thinkingConfig"] = dict(thinkingLevel=self.options.effort.upper())
        self.contents = [dict(role="user", parts=[dict(text=first_message)])]
        self.login = None
        if self.options.vertex_project:
            self.url = (f"https://aiplatform.googleapis.com/v1/projects/{self.options.vertex_project}/locations/global/"
                        f"publishers/google/models/{self.options.model}:generateContent")
        else:
            base = self.options.base_url or "https://generativelanguage.googleapis.com/v1beta"
            self.url = f"{base}/models/{self.options.model}:generateContent"

    def headers(self):
        if not self.options.vertex_project:
            return {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
        import google.auth
        import google.auth.transport.requests
        if self.login is None:
            self.login = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])[0]
        if not self.login.valid:
            self.login.refresh(google.auth.transport.requests.Request())
        return {"Authorization": "Bearer " + self.login.token}

    def reply(self):
        r = post(self.url, self.headers, dict(self.body, contents=self.contents))
        candidate = (r.get("candidates") or [{}])[0]
        parts = candidate.get("content", {}).get("parts") or []
        reason = candidate.get("finishReason", "")
        if parts:
            self.contents.append(dict(role="model", parts=parts))
        calls = []
        for i, part in enumerate(parts):
            if "functionCall" in part:
                call = part["functionCall"]
                calls.append(Call(call.get("id") or f"noid{i}", call.get("name"), call.get("args") or {}))
        if reason in self.SAFETY or (r.get("promptFeedback") or {}).get("blockReason"):
            stop = "safety"
        else:
            stop = {"MAX_TOKENS": "cut", "MALFORMED_FUNCTION_CALL": "malformed"}.get(reason, "tools" if calls else "end")
        used = r.get("usageMetadata", {})
        cached, thoughts = used.get("cachedContentTokenCount") or 0, used.get("thoughtsTokenCount") or 0
        usage = dict(cache_read=cached, cache_write=0, out=(used.get("candidatesTokenCount") or 0) + thoughts, thoughts=thoughts)
        usage["in"] = max(0, (used.get("promptTokenCount") or 0) - cached)
        log = [{k: v for k, v in part.items() if k != "thoughtSignature"} for part in parts]
        return Reply(calls, stop, self.options.prices.dollars(usage), usage, log, reason)

    def add_results(self, results):
        parts = []
        for r in results:
            answer = dict(name=r.name, response=dict(output=r.text))
            if not r.call_id.startswith("noid"):
                answer["id"] = r.call_id
            parts.append(dict(functionResponse=answer))
        self.contents.append(dict(role="user", parts=parts))

    def add_text(self, text):
        self.contents.append(dict(role="user", parts=[dict(text=text)]))


class OpenAICompatible(Agent):
    """Any server with the chat completions interface of OpenAI (OpenAI itself, vLLM, SGLang, llama.cpp and others).

    --base-url names the server up to and including /v1. A key, if the server wants one, stands in OPENAI_API_KEY.
    """
    MAX_TOKENS = 16000
    STOPS = {"length": "cut", "content_filter": "safety"}

    def start(self, system, first_message, tools):
        base = (self.options.base_url or "https://api.openai.com/v1").rstrip("/")
        self.url = base + "/chat/completions"
        limit = "max_completion_tokens" if "api.openai.com" in base else "max_tokens"
        self.body = {"model": self.options.model, limit: self.MAX_TOKENS,
                     "tools": [dict(type="function", function=t) for t in tools]}
        if self.options.effort:
            self.body["reasoning_effort"] = self.options.effort
        self.messages = [dict(role="system", content=system), dict(role="user", content=first_message)]
        key = os.environ.get("OPENAI_API_KEY")
        self.headers = {"Authorization": f"Bearer {key}"} if key else {}

    def reply(self):
        r = post(self.url, self.headers, dict(self.body, messages=self.messages))
        choice = r["choices"][0]
        message = choice["message"]
        self.messages.append({"role": "assistant", "content": message.get("content") or "",
                              **{k: message[k] for k in ("tool_calls", "reasoning_content") if message.get(k)}})
        calls = []
        for call in message.get("tool_calls") or []:
            try:
                arguments = json.loads(call["function"]["arguments"])
            except ValueError:
                arguments = {}
            calls.append(Call(call["id"], call["function"]["name"], arguments if isinstance(arguments, dict) else {}))
        reason = choice.get("finish_reason") or ""
        used = r.get("usage") or {}
        cached = (used.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        usage = {"in": used.get("prompt_tokens", 0) - cached, "out": used.get("completion_tokens", 0),
                 "cache_read": cached, "cache_write": 0}
        return Reply(calls, self.STOPS.get(reason, "tools" if calls else "end"), self.options.prices.dollars(usage), usage,
                     [message], reason)

    def add_results(self, results):
        self.messages += [dict(role="tool", tool_call_id=r.call_id, content=r.text) for r in results]

    def add_text(self, text):
        self.messages.append(dict(role="user", content=text))


# ---------------------------------------------------------------- an agent without a model, for tests
class Scripted(Agent):
    """Sends the cells of a Python file (--script FILE), then calls finish. A cell starts after a line "# %%"."""

    def start(self, system, first_message, tools):
        with open(self.options.script, encoding="utf-8") as f:
            self.cells = [cell.strip("\n") for cell in re.split(r"(?m)^# %%.*$", f.read())[1:]]
        self.replies, self.not_yet = 0, False

    def reply(self):
        self.replies += 1
        if self.cells:
            call = Call(f"call{self.replies}", "python", dict(code=self.cells.pop(0)))
        elif self.not_yet:  # finish was refused because of the minimum effort: an empty call
            call = Call(f"call{self.replies}", "python", dict(code="pass"))
            self.not_yet = False
        else:
            call = Call(f"call{self.replies}", "finish", dict(note="The script has ended."))
        return Reply([call], "tools", log=[dict(name=call.name, arguments=call.arguments)], raw_stop="scripted")

    def add_results(self, results):
        self.not_yet = any(r.name == "finish" and r.is_error for r in results)

    def add_text(self, text):
        pass


KINDS = {"anthropic": Anthropic, "gemini": Gemini, "openai": OpenAICompatible, "scripted": Scripted}


def make_agent(kind, options):
    """kind: one of KINDS, or file:Class for an own agent (file without .py, on the Python path)."""
    if kind in KINDS:
        if kind != "scripted" and not (options.model and options.prices):
            raise SystemExit(f"--agent {kind} needs --model and --prices")
        return KINDS[kind](options)
    module, _, name = kind.partition(":")
    if not name:
        raise SystemExit(f"unknown agent {kind!r}: use one of {', '.join(KINDS)}, or file:Class")
    return getattr(importlib.import_module(module), name)(options)
