"""
Shared helpers for LangGraph Course 4 (RAG). You don't need to edit this file, but reading it is encouraged!

- call_claude(): one place where we talk to the real Claude API
- text_of():     pulls the plain text out of Claude's reply
- FakeClaude:    a pretend Claude used by the self-checks (free, fast, always gives the same answers)
"""
import copy
import os
import pathlib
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
                if sep and key.strip() == "ANTHROPIC_API_KEY" and value:   # ignore an empty value
                    os.environ["ANTHROPIC_API_KEY"] = value
                    return True
    return False


def real_client() -> anthropic.Anthropic:
    """The real Claude. Used when you run an exercise with 'live'."""
    if not load_api_key():
        print("Live mode needs an Anthropic API key, and none was found.\n"
              "  1. Create one at https://platform.claude.com (API keys); the account needs credits.\n"
              "  2. Put it in a file called .env in the course folder:  ANTHROPIC_API_KEY=sk-ant-...\n"
              "The self-check (run without 'live') works without a key.")
        sys.exit(1)
    return anthropic.Anthropic()


def call_claude(client, messages, system=None, tools=None):
    """Send the conversation to Claude and return its reply (a response object).

    messages: the conversation so far, e.g. [{"role": "user", "content": "Hi!"}]
    system:   optional instructions for Claude ("You are a pirate...")
    tools:    optional list of tool definitions Claude may ask you to run (Module 3)
    """
    request = {
        "model": MODEL,
        "max_tokens": 16000,                     # upper limit on the reply length
        "messages": messages,
        "output_config": {"effort": "low"},      # how hard Claude thinks: low is quick and fine for chat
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
    """Join all the text blocks of Claude's reply into one string."""
    return "".join(block.text for block in response.content if block.type == "text")


# ---------------------------------------------------------------------------
# A pretend Claude for the self-checks
# ---------------------------------------------------------------------------
class FakeClaude:
    """Behaves like the real client (client.beta.messages.create(...)) but returns scripted replies
    and remembers every request it received, so the self-check can inspect what your code sent."""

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
    """A scripted reply where Claude just answers with text."""
    return SimpleNamespace(content=[TextBlock(type="text", text=text)], stop_reason="end_turn")


def fake_tool_calls(*calls):
    """A scripted reply where Claude asks to run one or more tools. Each call: (id, name, input_dict)."""
    blocks = [ToolUseBlock(type="tool_use", id=i, name=n, input=inp) for i, n, inp in calls]
    return SimpleNamespace(content=blocks, stop_reason="tool_use")


class PretendShopClaude:
    """A free, rule-based stand-in for Claude in the shop exercises (Modules 3 and 4), for the 'fake' mode.

    It is NOT intelligent: it looks for product names and a number in your question and asks for
    tools the same way the real Claude would, so you can watch your agent loop run without paying.
    It only uses tools your graph actually offers (it reads the `tools` list you send).
    """

    def __init__(self, products):
        self.products = [p.lower() for p in products]
        self.beta = self
        self.messages = self
        self.counter = 0

    def _new_id(self):
        self.counter += 1
        return f"toolu_pretend_{self.counter}"

    def create(self, **request):
        import re
        messages = request["messages"]
        offered = {t.get("name") for t in request.get("tools", [])}

        # The question = the last user message that is plain text (not tool results)
        start = max(i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str))
        question = messages[start]["content"].lower()

        # Which tools already ran for this question, and what they returned
        calls, results = {}, {}
        for m in messages[start + 1:]:
            for b in m["content"] if isinstance(m["content"], list) else []:
                if b.get("type") == "tool_use":
                    calls[b["id"]] = b
                elif b.get("type") == "tool_result":
                    results[b["tool_use_id"]] = b
        done = [(calls[i], results[i]) for i in calls if i in results]
        def ran(name, **inp):
            return any(c["name"] == name and all(c["input"].get(k) == v for k, v in inp.items()) for c, _ in done)

        mentioned = [p for p in self.products if p in question]
        numbers = re.findall(r"\d+", question)
        quantity = int(numbers[0]) if numbers else None
        wants_order = any(w in question for w in ("order", "buy"))

        # 1) "What do you sell?"
        if "list_products" in offered and not ran("list_products") and not mentioned \
                and any(w in question for w in ("sell", "products", "menu", "have")):
            return fake_tool_calls((self._new_id(), "list_products", {}))
        # 2) Prices for every product mentioned (several tools in ONE reply)
        missing = [p for p in mentioned if "get_price" in offered and not ran("get_price", product=p)]
        if missing:
            return fake_tool_calls(*[(self._new_id(), "get_price", {"product": p}) for p in missing])
        prices = {c["input"]["product"]: float(r["content"]) for c, r in done if c["name"] == "get_price"}
        # 3) Place an order (Module 4)
        if wants_order and mentioned and "place_order" in offered and not ran("place_order"):
            return fake_tool_calls((self._new_id(), "place_order",
                                    {"product": mentioned[0], "quantity": quantity or 1}))
        # 4) Multiply price x quantity (Module 3)
        if quantity and mentioned and "multiply" in offered and not wants_order \
                and not ran("multiply", a=prices.get(mentioned[0])):
            return fake_tool_calls((self._new_id(), "multiply", {"a": prices[mentioned[0]], "b": quantity}))

        # 5) Final answer, built from the tool results
        lines = []
        for call, result in done:
            if call["name"] == "get_price":
                lines.append(f"{call['input']['product']} costs ${float(result['content']):.2f} each.")
            elif call["name"] == "multiply":
                lines.append(f"{call['input']['b']:g} x ${call['input']['a']:.2f} = ${float(result['content']):.2f}.")
            elif call["name"] == "place_order":
                lines.append("OK, I did NOT place the order." if result.get("is_error") else f"Done: {result['content']}.")
            else:
                lines.append(f"{call['name']} says: {result['content']}")
        if not lines:
            lines.append(f"I'm the pretend Claude, so I only understand simple shop questions about "
                         f"{', '.join(self.products)}. Try: 'How much do 3 coffees cost?'")
        return fake_text("(pretend) " + " ".join(lines))


class PretendTodoClaude:
    """A free, rule-based stand-in for Claude in the final challenge, for the 'fake' mode.

    Understands simple sentences like:
      "add buy milk and call mom" / "remind me to water the plants"
      "what's on my list?" / "show my list"
      "remove 1" / "I finished number 2"
    """

    def __init__(self):
        self.beta = self
        self.messages = self
        self.counter = 0

    def _new_id(self):
        self.counter += 1
        return f"toolu_pretend_{self.counter}"

    def create(self, **request):
        import re
        messages = request["messages"]
        offered = {t.get("name") for t in request.get("tools", [])}
        start = max(i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str))
        question = messages[start]["content"].strip()
        lower = question.lower()

        # Tool results already back for this question? Then answer with them.
        results = [b for m in messages[start + 1:] if isinstance(m["content"], list)
                   for b in m["content"] if b.get("type") == "tool_result"]
        if results:
            return fake_text("(pretend) " + " | ".join(r["content"] for r in results))

        number = re.search(r"\d+", lower)
        if "remove_todo" in offered and number and any(
                w in lower for w in ("remove", "delete", "done", "finished", "take off", "completed")):
            return fake_tool_calls((self._new_id(), "remove_todo", {"number": int(number.group())}))

        match = re.search(r"(?:remind me to|i need to|add|todo)\s+(.+)", question, re.IGNORECASE)
        if "add_todo" in offered and match:
            tasks = [t.strip(" .!") for t in re.split(r"\s+and\s+(?:also\s+)?(?:to\s+)?", match.group(1)) if t.strip(" .!")]
            return fake_tool_calls(*[(self._new_id(), "add_todo", {"task": t}) for t in tasks])

        if "list_todos" in offered and any(w in lower for w in ("list", "what", "show", "to do", "todo")):
            return fake_tool_calls((self._new_id(), "list_todos", {}))

        return fake_text("(pretend) I'm the pretend Claude, so I only understand simple sentences. Try: "
                         "'add buy milk and call mom', 'what's on my list?', or 'remove 1'.")


class PretendRagClaude:
    """A free, rule-based stand-in for Claude in the RAG exercises, for the 'fake' mode.

    It doesn't understand anything. It finds the source chunk that shares the most words with the
    question and answers with it, plus its citation, like "(pretend) ... [shipping-2]".
    With a search_docs tool on offer (Module 4), it first asks to search for the question.
    """

    def __init__(self):
        self.beta = self
        self.messages = self
        self.counter = 0

    def create(self, **request):
        import re
        from rag_library import NO_ANSWER, tokenize
        messages = request["messages"]
        offered = {t.get("name") for t in request.get("tools", [])}
        start = max(i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str))
        user_text = messages[start]["content"]

        if "search_docs" in offered:
            results = [b["content"] for m in messages[start + 1:] if isinstance(m["content"], list)
                       for b in m["content"] if b.get("type") == "tool_result"]
            if not results:
                self.counter += 1
                return fake_tool_calls((f"toolu_pretend_{self.counter}", "search_docs", {"query": user_text}))
            question, sources = user_text, "\n".join(results)
        else:   # Module 3 style: the sources and the question are inside one user message
            question = user_text.split("Question:")[-1].strip()
            sources = user_text

        best, best_score = None, 0
        q = set(tokenize(question))
        for source_id, text in re.findall(r"^\[([\w.-]+)\] (.+)$", sources, re.MULTILINE):
            score = len(q & set(tokenize(text)))      # how many question words this chunk contains
            if score > best_score:
                best, best_score = f"{text} [{source_id}]", score
        return fake_text(f"(pretend) {best}" if best else f"(pretend) {NO_ANSWER}")


def node_path(graph, graph_input, config=None):
    """Run the graph and return the list of node names it visited, in order."""
    path = []
    for step in graph.stream(graph_input, config, stream_mode="updates"):
        path.extend(name for name in step if name != "__interrupt__")
    return path


def last_text(result) -> str:
    """The text of the last message in a graph result (Claude's final answer)."""
    content = result["messages"][-1]["content"]
    if isinstance(content, str):
        return content
    return "".join(b["text"] for b in content if b["type"] == "text")
