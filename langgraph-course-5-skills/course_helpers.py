"""
Shared helpers for LangGraph Course 5 (Agent Skills). You don't need to edit this file, but reading it is encouraged!

- call_claude(): one place where we talk to the real Claude API
- text_of(), last_text(): pull the plain text out of a reply / a graph result
- FakeClaude:  a pretend Claude used by the self-checks (free, always gives the same answers)
- PretendSkillClaude: a rule-based pretend Claude for the 'fake' chat mode
"""
import copy
import os
import pathlib
import re
import sys
from types import SimpleNamespace

import anthropic
from anthropic.types import TextBlock, ToolUseBlock

MODEL = "claude-opus-5-5"   # the Claude model every exercise uses


# ---------------------------------------------------------------------------
# Talking to the real Claude
# ---------------------------------------------------------------------------
def load_api_key() -> bool:
    """Look for ANTHROPIC_API_KEY in a .env file in the course folder, then in its parent folder."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return True
    here = pathlib.Path(__file__).resolve().parent
    for folder in (here, here.parent):
        env_file = folder / ".env"
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                key, sep, value = line.partition("=")
                value = value.strip().strip('"').strip("'")
                if sep and key.strip() == "ANTHROPIC_API_KEY" and value:
                    os.environ["ANTHROPIC_API_KEY"] = value
                    return True
    return False


def real_client() -> anthropic.Anthropic:
    """The real Claude. Used when you run an exercise with 'live'."""
    if not load_api_key():
        print("Live mode needs an Anthropic API key, and none was found.\n"
              "  1. Create one at https://platform.claude.com (API keys); the account needs credits.\n"
              "  2. Put it in a file called .env in the course folder:  ANTHROPIC_API_KEY=sk-ant-...\n"
              "The self-check and 'fake' mode work without a key.")
        sys.exit(1)
    return anthropic.Anthropic()


def call_claude(client, messages, system=None, tools=None):
    """Send the conversation to Claude and return its reply (a response object)."""
    request = {
        "model": MODEL,
        "max_tokens": 16000,
        "messages": messages,
        "output_config": {"effort": "low"},      # quick thinking: fine for these exercises
        # Safety net: if Claude declines a request, the API retries it on a backup model automatically.
        "betas": ["server-side-fallback-2026-07-01"],
        "fallbacks": "default",
    }
    if system:
        request["system"] = system
    if tools:
        request["tools"] = tools
    return client.beta.messages.create(**request)


def text_of(response) -> str:
    return "".join(block.text for block in response.content if block.type == "text")


def last_text(result) -> str:
    """The text of the last message in a graph result (Claude's final answer)."""
    content = result["messages"][-1]["content"]
    if isinstance(content, str):
        return content
    return "".join(b["text"] for b in content if b["type"] == "text")


# ---------------------------------------------------------------------------
# A pretend Claude for the self-checks
# ---------------------------------------------------------------------------
class FakeClaude:
    """Returns scripted replies and remembers every request, so the self-check can inspect them."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.beta = self
        self.messages = self

    def create(self, **request):
        self.requests.append(copy.deepcopy(request))
        if not self.replies:
            raise RuntimeError("Claude was called more times than expected. Is your loop stopping?")
        return self.replies.pop(0)


def fake_text(text):
    return SimpleNamespace(content=[TextBlock(type="text", text=text)], stop_reason="end_turn")


def fake_tool_calls(*calls):
    """Each call: (id, name, input_dict)."""
    blocks = [ToolUseBlock(type="tool_use", id=i, name=n, input=inp) for i, n, inp in calls]
    return SimpleNamespace(content=blocks, stop_reason="tool_use")


def node_path(graph, graph_input, config=None):
    path = []
    for step in graph.stream(graph_input, config, stream_mode="updates"):
        path.extend(name for name in step if name != "__interrupt__")
    return path


# ---------------------------------------------------------------------------
# A rule-based pretend Claude for the 'fake' chat mode
# ---------------------------------------------------------------------------
def _words(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 3}


class PretendSkillClaude:
    """Free, rule-based stand-in for Claude in the skills exercises.

    It reads the skill list from the system prompt, loads the skill whose description shares the most
    words with your question, then calls the skill's tools (filling numbers and options from your
    question), reads a file the instructions mention, and finally answers. It does NOT understand
    anything, but it uses skills the same way the real Claude does, so you can watch your graph work.
    """

    def __init__(self):
        self.beta = self
        self.messages = self
        self.counter = 0

    def _call(self, name, args):
        self.counter += 1
        return fake_tool_calls((f"toolu_pretend_{self.counter}", name, args))

    def create(self, **request):
        messages = request["messages"]
        system = request.get("system") or ""
        offered = {t["name"]: t for t in request.get("tools", [])}
        catalog = dict(re.findall(r"^- ([\w-]+): (.+)$", system, re.MULTILINE))
        start = max(i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str))
        question = messages[start]["content"]

        # What happened already (whole conversation for loaded skills, this turn for tool calls)
        calls, results = {}, {}
        for idx, m in enumerate(messages):
            for b in m["content"] if isinstance(m["content"], list) else []:
                if b.get("type") == "tool_use":
                    calls[b["id"]] = (idx, b)
                elif b.get("type") == "tool_result":
                    results[b["tool_use_id"]] = b
        done = [(idx, b, results[i]) for i, (idx, b) in calls.items() if i in results]
        loaded = {b["input"].get("name"): r["content"] for _, b, r in done
                  if b["name"] == "load_skill" and not r.get("is_error")}
        this_turn = [(b, r) for idx, b, r in done if idx > start]

        # 1) Load the best-matching skill
        scores = {name: len(_words(question) & _words(desc)) for name, desc in catalog.items()}
        best = max(scores, key=scores.get) if scores else None
        if best and scores[best] > 0 and best not in loaded and "load_skill" in offered:
            return self._call("load_skill", {"name": best})

        # 2) Call a skill tool we haven't called this turn, filling inputs from the question
        used = {b["name"] for b, _ in this_turn}
        numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", question)]
        for name, tool in offered.items():
            if name in ("load_skill", "read_skill_file") or name in used:
                continue
            args, nums = {}, list(numbers)
            for prop, spec in tool["input_schema"].get("properties", {}).items():
                if spec.get("type") in ("number", "integer") and nums:
                    args[prop] = nums.pop(0)
                elif spec.get("type") == "boolean":
                    args[prop] = prop.lower() in question.lower()
                elif spec.get("type") == "string":
                    options = spec.get("enum", [])
                    args[prop] = next((o for o in options if o.lower() in question.lower()), options[0] if options else question)
            if all(r in args for r in tool["input_schema"].get("required", [])):
                return self._call(name, args)

        relevant = bool(best) and scores[best] > 0
        if not relevant:
            return fake_text(f"(pretend) I don't have a skill for that. My skills: {', '.join(catalog) or 'none'}.")

        # 3) No tool answered the question: read a file the loaded skill's instructions mention
        used_tools = used - {"load_skill", "read_skill_file"}
        if best in loaded and not used_tools and "read_skill_file" in offered and "read_skill_file" not in used:
            mentioned = re.findall(r"\b([\w-]+\.md)\b", loaded[best])
            if mentioned:
                return self._call("read_skill_file", {"skill": best, "filename": mentioned[0]})

        # 4) Answer
        if this_turn:
            useful = [r["content"] for b, r in this_turn if b["name"] != "load_skill" and not r.get("is_error")]
            if useful:
                return fake_text(f"(pretend, using {best}) " + " ".join(c.replace("\n", " ") for c in useful))
        if best in loaded:
            first = next((l for l in loaded[best].splitlines() if l.strip() and not l.startswith("#")), "")
            return fake_text(f"(pretend, using {best}) Following the skill: {first}")
        return fake_text(f"(pretend) I don't have a skill for that. My skills: {', '.join(catalog) or 'none'}.")


# ---------------------------------------------------------------------------
# Self-check runner: one OK / NOK per TODO, each TODO tested on its own
# ---------------------------------------------------------------------------
import pathlib  # used by the self-check runner
import sys


class Nok(Exception):
    """Raised by a TODO's test when the answer isn't right yet; the message says what was expected."""


def expect(condition, message):
    """In a TODO's test: stop with NOK and this message when the condition is false."""
    if not condition:
        raise Nok(message)


class ready_made:
    """While one TODO is tested, use the ready-made version of the other TODOs it needs,
    so a mistake in TODO 2 can't make TODO 4 fail too.
        with ready_made(globals(), grade=ref.grade): ...   (put back afterwards)"""

    def __init__(self, namespace, **replacements):
        self.namespace, self.replacements, self.saved = namespace, replacements, {}

    def __enter__(self):
        self.saved = {name: self.namespace.get(name) for name in self.replacements}
        self.namespace.update(self.replacements)

    def __exit__(self, *exc):
        self.namespace.update(self.saved)
        return False


def crash_line(error):
    """Where in the learner's code a crash happened, e.g. ' (exercise.py line 79, in number_close)'."""
    import traceback
    frames = [f for f in traceback.extract_tb(error.__traceback__)
              if f.filename.endswith("exercise.py") and not f.name.startswith("todo")]
    return f" (exercise.py line {frames[-1].lineno}, in {frames[-1].name})" if frames else ""


def solution(module):
    """The reference answer of a module (solutions/<module>.py), so a TODO's test can borrow the
    other TODOs it builds on without depending on the learner's versions of them."""
    import importlib.util
    path = pathlib.Path(__file__).resolve().parent / "solutions" / f"{module}.py"
    spec = importlib.util.spec_from_file_location(f"solution_{module}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def as_tuple(value):
    """(passed, reason) answers may come back as a tuple or a list; anything else stays as it is."""
    return tuple(value) if isinstance(value, (tuple, list)) else value


def run_todo_tests(tests, done_message, how_to_run="exercise.py"):
    """Run one test per TODO and print [OK] or [NOK] for each. A failing TODO doesn't stop the others.
    tests: [(todo, test_function), ...]; a test returns a short note when the TODO is right, or raises Nok.
    Test a single TODO with:  exercise.py todo 3"""
    args = sys.argv[1:]
    only = args[args.index("todo") + 1] if "todo" in args and args.index("todo") + 1 < len(args) else None
    ran = ok = 0
    for todo, test in tests:
        if only is not None and str(todo) != only:
            continue
        ran += 1
        try:
            note = test()
            print(f"[OK]  TODO {todo}: {note}")
            ok += 1
        except Nok as e:
            print(f"[NOK] TODO {todo}: {e}")
        except Exception as e:
            print(f"[NOK] TODO {todo} crashed: {type(e).__name__}: {e}{crash_line(e)}")
    if not ran:
        print(f"There is no TODO {only} here. The TODOs are: {', '.join(str(t) for t, _ in tests)}")
        return
    print(f"\n{ok} of {ran} TODO{'s' if ran != 1 else ''} OK")
    if only is None and ok == ran:
        print("\n" + done_message)
    elif only is None:
        print(f"Fix the NOK ones and run again. To test one TODO only:  {how_to_run} todo <number>")


async def arun_todo_tests(tests, done_message, how_to_run="exercise.py"):
    """Like run_todo_tests, for an async self-check: a test may be an async function."""
    import inspect
    args = sys.argv[1:]
    only = args[args.index("todo") + 1] if "todo" in args and args.index("todo") + 1 < len(args) else None
    ran = ok = 0
    for todo, test in tests:
        if only is not None and str(todo) != only:
            continue
        ran += 1
        try:
            note = test()
            if inspect.isawaitable(note):
                note = await note
            print(f"[OK]  TODO {todo}: {note}")
            ok += 1
        except Nok as e:
            print(f"[NOK] TODO {todo}: {e}")
        except Exception as e:
            print(f"[NOK] TODO {todo} crashed: {type(e).__name__}: {e}{crash_line(e)}")
    if not ran:
        print(f"There is no TODO {only} here. The TODOs are: {', '.join(str(t) for t, _ in tests)}")
        return
    print(f"\n{ok} of {ran} TODO{'s' if ran != 1 else ''} OK")
    if only is None and ok == ran:
        print("\n" + done_message)
    elif only is None:
        print(f"Fix the NOK ones and run again. To test one TODO only:  {how_to_run} todo <number>")
