"""
Shared helpers for LangGraph Course 3. You don't need to edit this file, but reading it is encouraged!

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


class PretendTeamClaude:
    """A free, rule-based stand-in for the multi-agent team (Course 3, Module 1), for the 'fake' mode.

    It looks at the system prompt to know which agent is asking:
      - the ROUTER (system prompt mentions "router") gets one word back: shop / translator / general
      - the SHOP agent (it offers a get_price tool) is handled like PretendShopClaude
      - the TRANSLATOR and GENERAL agents get a short pretend answer
    """

    def __init__(self, products):
        self.products = [p.lower() for p in products]
        self.shop = PretendShopClaude(products)
        self.beta = self
        self.messages = self

    def create(self, **request):
        system = (request.get("system") or "").lower()
        offered = {t.get("name") for t in request.get("tools", [])}
        last_text = next((m["content"] for m in reversed(request["messages"])
                          if m["role"] == "user" and isinstance(m["content"], str)), "")
        lower = last_text.lower()

        if "router" in system:
            if any(w in lower for w in ("translate", "spanish", "french", "in english")):
                return fake_text("translator")
            if any(p in lower for p in self.products) or any(w in lower for w in ("price", "cost", "order", "buy", "sell")):
                return fake_text("shop")
            return fake_text("general")
        if "get_price" in offered:
            return self.shop.create(**request)
        if "translat" in system:
            return fake_text(f"(pretend translator) I would translate: '{last_text}'")
        return fake_text(f"(pretend general assistant) You asked: '{last_text}'. A real Claude would answer here.")


# ---------------------------------------------------------------------------
# The shop agent from Course 2 (done for you: you built this yourself in Modules 3 and 4)
# ---------------------------------------------------------------------------
PRICES = {"coffee": 4.5, "tea": 3.0, "cake": 6.0}
ORDERS = []   # every placed order ends up here

SHOP_SYSTEM = ("You are a shop assistant. Use the tools for prices and math; never guess them. "
               "Only place an order when the customer clearly asks for one.")


def get_price(product: str) -> float:
    return PRICES.get(product.lower(), 0.0)


def multiply(a: float, b: float) -> float:
    return a * b


def place_order(product: str, quantity: int) -> str:
    ORDERS.append((product, quantity))
    return f"Order #{len(ORDERS)} placed: {quantity} x {product}"


SHOP_TOOLS = [
    {"name": "get_price", "description": "Get the price in USD of one unit of a product.",
     "input_schema": {"type": "object", "properties": {"product": {"type": "string"}}, "required": ["product"]}},
    {"name": "multiply", "description": "Multiply two numbers.",
     "input_schema": {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                      "required": ["a", "b"]}},
]
ORDER_TOOL = {"name": "place_order", "description": "Place an order for a product. Needs customer approval.",
              "input_schema": {"type": "object",
                               "properties": {"product": {"type": "string"}, "quantity": {"type": "integer"}},
                               "required": ["product", "quantity"]}}
SHOP_FUNCTIONS = {"get_price": get_price, "multiply": multiply, "place_order": place_order}


def build_shop_agent(get_client, with_orders=False, checkpointer=None):
    """The Course 2 shop agent:  START -> agent <-> tools -> END.

    get_client:   a function that returns the current client, e.g.  lambda: client
                  (so the agent always uses whatever client the exercise has set: fake, pretend or real)
    with_orders:  also offer place_order, which asks for approval with interrupt() (Course 2, Module 4)
    """
    import operator
    from typing import Annotated, TypedDict
    from langgraph.graph import StateGraph, START, END
    from langgraph.types import interrupt

    tools_offered = SHOP_TOOLS + ([ORDER_TOOL] if with_orders else [])

    class ShopState(TypedDict):
        messages: Annotated[list, operator.add]

    def agent(state):
        response = call_claude(get_client(), state["messages"], system=SHOP_SYSTEM, tools=tools_offered)
        return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}

    def tools(state):
        results = []
        for block in state["messages"][-1]["content"]:
            if block["type"] != "tool_use":
                continue
            if block["name"] == "place_order":
                inp = block["input"]
                answer = interrupt(f"Claude wants to order {inp['quantity']} x {inp['product']}. Approve? (yes/no)")
                if str(answer).strip().lower() != "yes":
                    results.append({"type": "tool_result", "tool_use_id": block["id"],
                                    "content": "The customer declined this order. Do not place it.", "is_error": True})
                    continue
            result = SHOP_FUNCTIONS[block["name"]](**block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": str(result)})
        return {"messages": [{"role": "user", "content": results}]}

    def route(state):
        return "tools" if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]) else END

    builder = StateGraph(ShopState)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=checkpointer)


def last_text(result) -> str:
    """The text of the last message in a graph result (Claude's final answer)."""
    content = result["messages"][-1]["content"]
    if isinstance(content, str):
        return content
    return "".join(b["text"] for b in content if b["type"] == "text")


def node_path(graph, graph_input, config=None):
    """Run the graph and return the list of node names it visited, in order."""
    path = []
    for step in graph.stream(graph_input, config, stream_mode="updates"):
        path.extend(name for name in step if name != "__interrupt__")
    return path
