"""
Shared helpers for LangGraph Course 6 (Agent Harness). You don't need to edit this file, but reading it is encouraged!

- call_claude(): one place where we talk to the real Claude API
- text_of(), last_text(): pull the plain text out of a reply / a graph result
- the workspace tools: list_files, read_file, write_file, delete_file, count_words
  (plain Python functions working inside the workspace/ folder)
- FakeClaude: a pretend Claude used by the self-checks (free, always gives the same answers)
- PretendHarnessClaude: a rule-based pretend Claude for the 'fake' chat mode
"""
import copy
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
from types import SimpleNamespace

import anthropic
from anthropic.types import TextBlock, ToolUseBlock

MODEL = "claude-opus-5-5"   # the Claude model every exercise uses
PRICE_PER_MTOK = {"input": 4.00, "output": 20.00}   # Claude Opus 5.5, dollars per million tokens
COURSE = pathlib.Path(__file__).resolve().parent
WORKSPACE = COURSE / "workspace"


# ---------------------------------------------------------------------------
# Talking to the real Claude
# ---------------------------------------------------------------------------
def load_api_key() -> bool:
    """Look for ANTHROPIC_API_KEY in a .env file in the course folder, then in its parent folder."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return True
    for folder in (COURSE, COURSE.parent):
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


def call_claude(client, messages, system=None, tools=None, max_tokens=16000):
    """Send the conversation to Claude and return its reply (a response object)."""
    request = {
        "model": MODEL,
        "max_tokens": max_tokens,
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
    """The text of the last assistant message in a graph result (Claude's final answer)."""
    for message in reversed(result["messages"]):
        if message["role"] != "assistant":
            continue
        content = message["content"]
        if isinstance(content, str):
            return content
        return "".join(b["text"] for b in content if b["type"] == "text")
    return ""


# ---------------------------------------------------------------------------
# The workspace tools (plain Python: the harness decides when they may run)
# ---------------------------------------------------------------------------
_root = [WORKSPACE]


def set_workspace(path):
    _root[0] = pathlib.Path(path)


def workspace():
    return _root[0]


def scratch_workspace():
    """A throw-away copy of workspace/ for the self-checks, so your real files never change."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="harness_ws_"))
    shutil.copytree(WORKSPACE, folder, dirs_exist_ok=True)
    set_workspace(folder)
    return folder


def list_files() -> str:
    root = workspace()
    return "\n".join(sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()))


def read_file(path: str) -> str:
    return (workspace() / path).read_text(encoding="utf-8")


def write_file(path: str, content: str) -> str:
    target = workspace() / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Wrote {len(content)} characters to {path}"


def delete_file(path: str) -> str:
    (workspace() / path).unlink()
    return f"Deleted {path}"


def count_words(path: str) -> str:
    return f"{path} has {len(read_file(path).split())} words"


# Tool descriptions for Claude (Module 1 uses these ready-made; in Module 2 you build your own registry)
SPECS = {
    "list_files": {"name": "list_files", "description": "List every file in the workspace.",
                   "input_schema": {"type": "object", "properties": {}, "required": []}},
    "read_file": {"name": "read_file", "description": "Read a text file from the workspace.",
                  "input_schema": {"type": "object", "properties": {
                      "path": {"type": "string", "description": "Path inside the workspace, e.g. menu.md"}},
                      "required": ["path"]}},
    "write_file": {"name": "write_file", "description": "Create or overwrite a text file in the workspace.",
                   "input_schema": {"type": "object", "properties": {
                       "path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}},
    "delete_file": {"name": "delete_file", "description": "Delete a file from the workspace.",
                    "input_schema": {"type": "object", "properties": {"path": {"type": "string"}},
                                     "required": ["path"]}},
    "count_words": {"name": "count_words", "description": "Count the words in a workspace file.",
                    "input_schema": {"type": "object", "properties": {"path": {"type": "string"}},
                                     "required": ["path"]}},
}
FUNCTIONS = {"list_files": list_files, "read_file": read_file, "write_file": write_file,
             "delete_file": delete_file, "count_words": count_words}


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


def _usage(input_tokens, output_tokens):
    return SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens)


def fake_text(text, input_tokens=500, output_tokens=50, stop_reason="end_turn"):
    return SimpleNamespace(content=[TextBlock(type="text", text=text)], stop_reason=stop_reason,
                           usage=_usage(input_tokens, output_tokens))


def fake_tool_calls(*calls, input_tokens=500, output_tokens=50):
    """Each call: (id, name, input_dict)."""
    blocks = [ToolUseBlock(type="tool_use", id=i, name=n, input=inp) for i, n, inp in calls]
    return SimpleNamespace(content=blocks, stop_reason="tool_use", usage=_usage(input_tokens, output_tokens))


def node_path(graph, graph_input, config=None):
    path = []
    for step in graph.stream(graph_input, config, stream_mode="updates"):
        path.extend(name for name in step if name != "__interrupt__")
    return path


# ---------------------------------------------------------------------------
# A rule-based pretend Claude for the 'fake' chat mode
# ---------------------------------------------------------------------------
SUMMARY_REQUEST = "Summarize the conversation so far"


class PretendHarnessClaude:
    """Free, rule-based stand-in for Claude in the harness exercises.

    It reads your question for file names and verbs (list, read, write, delete, count), asks for the matching
    tools (several at once when it can, like the real Claude), and then answers with what the tools returned.
    Say "forever" to make it keep calling tools, so you can watch your step budget stop it.
    It does NOT understand anything, but it uses tools the same way the real Claude does.
    """

    def __init__(self):
        self.beta = self
        self.messages = self
        self.counter = 0

    def _reply(self, content, stop_reason, request):
        tokens = len(json.dumps(request.get("messages", []), default=str)) // 4
        return SimpleNamespace(content=content, stop_reason=stop_reason, usage=_usage(tokens, 60))

    def create(self, **request):
        messages = request["messages"]
        offered = {t["name"] for t in request.get("tools", [])}
        last = messages[-1]
        if isinstance(last["content"], str) and SUMMARY_REQUEST in last["content"]:
            asked = [m["content"].split("\n")[-1] for m in messages[:-1]
                     if m["role"] == "user" and isinstance(m["content"], str)]
            return self._reply([TextBlock(type="text", text="(pretend summary) Earlier the user asked: "
                                          + "; ".join(a[:60] for a in asked))], "end_turn", request)
        start = max(i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str))
        question = messages[start]["content"].split("\n")[-1]
        done, results = [], {}
        for m in messages[start + 1:]:
            for b in m["content"] if isinstance(m["content"], list) else []:
                if b.get("type") == "tool_use":
                    done.append((b["id"], b["name"], b["input"]))
                elif b.get("type") == "tool_result":
                    results[b["tool_use_id"]] = b
        plan = self._plan(question, offered)
        if "forever" in question.lower() and "list_files" in offered:
            if len(done) < 50:
                return self._calls([("list_files", {})], request)
        made = [json.dumps([n, i], sort_keys=True) for _, n, i in done]
        todo = [(n, i) for n, i in plan if json.dumps([n, i], sort_keys=True) not in made]
        if todo:
            return self._calls(todo, request)
        if not done:
            summary = next((m["content"] for m in messages if isinstance(m["content"], str)
                            and m["content"].startswith("Summary of the conversation")), None)
            if summary and any(w in question.lower() for w in ("earlier", "before", "remember")):
                return self._reply([TextBlock(type="text", text=f"(pretend) From my notes: {summary[:200]}")],
                                   "end_turn", request)
            return self._reply([TextBlock(type="text", text=(
                "(pretend) I can list, read, write, delete and count words in the workspace files. "
                "Try: 'list the files' or 'read menu.md'."))], "end_turn", request)
        parts = []
        for tid, name, _ in done:
            r = results.get(tid, {})
            content = r.get("content", "")
            content = content if isinstance(content, str) else json.dumps(content)
            short = content.replace("\n", " ")[:120]
            parts.append(f"{name} failed: {short}" if r.get("is_error") else f"{name}: {short}")
        return self._reply([TextBlock(type="text", text="(pretend) " + " | ".join(parts))], "end_turn", request)

    def _calls(self, calls, request):
        blocks = []
        for name, args in calls:
            self.counter += 1
            blocks.append(ToolUseBlock(type="tool_use", id=f"toolu_pretend_{self.counter}", name=name, input=args))
        return self._reply(blocks, "tool_use", request)

    @staticmethod
    def _plan(question, offered):
        low = question.lower()
        files = re.findall(r"[\w./\\-]+\.(?:md|txt|csv|json|py)", question)
        quoted = re.findall(r"['\"]([^'\"]+)['\"]", question)
        plan = []
        if any(w in low for w in ("list", "which files", "what files")) and "list_files" in offered:
            plan.append(("list_files", {}))
        if any(w in low for w in ("search", "find", "mention")) and "search_files" in offered:
            vocab = [w for w in ("latte", "espresso", "cappuccino", "croissant", "beans", "milk", "key") if w in low]
            if quoted or vocab:
                plan.append(("search_files", {"text": quoted[0] if quoted else vocab[0]}))
        for f in files:
            if any(w in low for w in ("replace", "change")) and len(quoted) >= 2 and "replace_in_file" in offered:
                plan.append(("replace_in_file", {"path": f, "old": quoted[0], "new": quoted[1]}))
            elif any(w in low for w in ("delete", "remove")) and "delete_file" in offered:
                plan.append(("delete_file", {"path": f}))
            elif any(w in low for w in ("write", "create", "save", "add")) and "write_file" in offered:
                plan.append(("write_file", {"path": f, "content": (quoted[0] if quoted else "(pretend) a note") + "\n"}))
            elif any(w in low for w in ("count", "words")) and "count_words" in offered:
                plan.append(("count_words", {"path": f}))
            elif "read_file" in offered:
                plan.append(("read_file", {"path": f}))
        return plan
