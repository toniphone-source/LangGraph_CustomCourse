"""
Shared helpers for LangGraph Course 9 (cost, speed and debugging). You don't need to edit this file, but
reading it is encouraged!

- PRICES: dollars per million tokens, per model and per kind of token
- clock(): the clock everything is timed with. Self-checks and fake mode use a FAKE clock, so timings are
  the same on every run and every PC; live mode uses the real one.
- the system under test: the Cerro Verde Coffee support agent (LangGraph), its tools and its settings
- SimClaude: a free stand-in for Claude that behaves like an API model where it matters for this course:
  it bills tokens like the API (input, output incl. thinking, cache writes and cache reads, with the 512-token
  minimum), takes time (pretend numbers), follows the effort setting, and has the weaknesses you'll debug.
- EVAL_CASES + grade(): a small eval, so no saving is ever bought with worse answers
"""
import copy
import hashlib
import json
import operator
import os
import pathlib
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from typing import Annotated, TypedDict

import anthropic
from anthropic.types import TextBlock, ToolUseBlock
from langgraph.graph import StateGraph, START, END

COURSE = pathlib.Path(__file__).resolve().parent
LOGS = COURSE / "logs"
OPUS, SONNET, HAIKU = "claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"
MODEL = OPUS

# Dollars per MILLION tokens (Claude API list prices when this course was written; check the pricing page
# before you quote them to anyone). Cache writes: 1.25x input for the 5-minute cache, 2x for the 1-hour one.
# Haiku 5.5's prices are for prompts up to 100K tokens; longer prompts cost more.
PRICES = {
    OPUS:   {"input": 4.00, "output": 20.00, "cache_write_5m": 5.00,  "cache_write_1h": 8.00, "cache_read": 0.20},
    SONNET: {"input": 2.00, "output": 10.00, "cache_write_5m": 2.50,  "cache_write_1h": 4.00, "cache_read": 0.10},
    HAIKU:  {"input": 0.10, "output": 0.50,  "cache_write_5m": 0.125, "cache_write_1h": 0.20, "cache_read": 0.01},
}
BATCH_DISCOUNT = 0.5          # the Message Batches API: half price on every token, for work nobody waits for
MIN_CACHE_TOKENS = 512        # shorter prefixes are never cached on these models (no error, just no cache)


# ---------------------------------------------------------------------------
# Clocks
# ---------------------------------------------------------------------------
class RealClock:
    def now(self):
        return time.perf_counter()

    def sleep(self, seconds):
        time.sleep(seconds)

    def run_parallel(self, functions):
        with ThreadPoolExecutor() as pool:
            return list(pool.map(lambda f: f(), functions))


class FakeClock:
    """Time only moves when something 'takes' time (a model call, a tool). Same numbers on every run."""

    def __init__(self, start=1000.0):
        self.t = start

    def now(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds

    def run_parallel(self, functions):
        """Run functions 'at the same time': each starts at the same moment; we end at the slowest one."""
        start, ends, results = self.t, [], []
        for f in functions:
            self.t = start
            results.append(f())
            ends.append(self.t)
        self.t = max(ends, default=start)
        return results


_clock = [FakeClock()]


def clock():
    return _clock[0]


def use_fake_clock():
    _clock[0] = FakeClock()
    return _clock[0]


def use_real_clock():
    _clock[0] = RealClock()
    return _clock[0]


# ---------------------------------------------------------------------------
# Talking to the real Claude
# ---------------------------------------------------------------------------
def load_api_key() -> bool:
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
    if not load_api_key():
        print("Live mode needs an Anthropic API key, and none was found.\n"
              "  1. Create one at https://platform.claude.com (API keys); the account needs credits.\n"
              "  2. Put it in a file called .env in the course folder:  ANTHROPIC_API_KEY=sk-ant-...\n"
              "The self-check and 'fake' mode work without a key.")
        sys.exit(1)
    use_real_clock()
    return anthropic.Anthropic()


def call_claude(client, messages, system=None, tools=None, model=MODEL, effort="low", max_tokens=16000, cache=False):
    """Send the conversation to Claude. cache=True puts a cache breakpoint at the end of the system prompt,
    so the tools + system prompt (the part that's the same on every call) can be read from the cache."""
    request = {"model": model, "max_tokens": max_tokens, "messages": messages, "output_config": {"effort": effort}}
    if model in (OPUS, SONNET):
        # Safety net: if Claude declines a request, the API retries it on a backup model automatically.
        request["betas"] = ["server-side-fallback-2026-07-01"]
        request["fallbacks"] = "default"
    if system:
        block = {"type": "text", "text": system}
        if cache:
            block["cache_control"] = {"type": "ephemeral"}
        request["system"] = [block]
    if tools:
        request["tools"] = tools
    return client.beta.messages.create(**request)


def text_of(response) -> str:
    return "".join(block.text for block in response.content if block.type == "text")


def final_answer(messages) -> str:
    for message in reversed(messages):
        if message["role"] == "assistant":
            c = message["content"]
            return c if isinstance(c, str) else "".join(b.get("text", "") for b in c if b.get("type") == "text")
    return ""


def tokens_of(value) -> int:
    """About 4 characters per token: the rule of thumb this course uses for estimates."""
    return len(value if isinstance(value, str) else json.dumps(value, default=str)) // 4


# ---------------------------------------------------------------------------
# The shop's data and the support agent's tools
# ---------------------------------------------------------------------------
ORDERS = {
    "1042": {"status": "shipped", "arrives": "Thursday", "items": "2 x house beans (250 g)"},
    "1043": {"status": "being packed", "arrives": "Saturday", "items": "1 x grinder"},
    "1044": {"status": "delivered", "arrives": "Monday (delivered)", "items": "3 x mugs"},
}
CATALOG = [
    {"name": "house beans (250 g)", "price": 9.90, "tags": "beans coffee medium roast",
     "description": "Our everyday medium roast from Colombia and Brazil. Notes of chocolate and caramel."},
    {"name": "decaf beans (250 g)", "price": 10.50, "tags": "beans coffee decaf",
     "description": "Swiss-water decaf with a round, nutty taste. Good for evenings."},
    {"name": "espresso blend (1 kg)", "price": 34.00, "tags": "beans coffee espresso dark roast",
     "description": "A darker blend made for espresso machines, with a thick crema."},
    {"name": "hand grinder", "price": 39.00, "tags": "grinder equipment",
     "description": "A steel burr hand grinder with 30 settings, from espresso to cold brew."},
    {"name": "pour-over kit", "price": 29.00, "tags": "brewer equipment filter",
     "description": "A ceramic dripper, 40 paper filters and a scoop."},
    {"name": "french press", "price": 24.00, "tags": "brewer equipment",
     "description": "A 1-litre glass French press with a steel frame."},
    {"name": "ceramic mug", "price": 12.00, "tags": "mug merchandise",
     "description": "A 300 ml mug in our forest green glaze."},
    {"name": "oat milk (1 l)", "price": 3.20, "tags": "milk dairy-free",
     "description": "Barista oat milk that foams well."},
    {"name": "gift card", "price": 25.00, "tags": "gift",
     "description": "A gift card for the shop and the web store, valid for two years."},
    {"name": "cold brew bottle", "price": 6.50, "tags": "cold brew drink",
     "description": "A 500 ml bottle of our 18-hour cold brew."},
]
for _i, (_origin, _notes) in enumerate([
        ("Ethiopia Yirgacheffe", "jasmine, lemon and bergamot"), ("Kenya Nyeri", "blackcurrant and grapefruit"),
        ("Guatemala Huehuetenango", "cocoa, apple and almond"), ("Peru Cajamarca", "brown sugar and plum"),
        ("Rwanda Nyamasheke", "red berries and black tea"), ("Costa Rica Tarrazu", "honey and orange"),
        ("Honduras Marcala", "milk chocolate and hazelnut"), ("Burundi Kayanza", "cranberry and rose"),
        ("Mexico Chiapas", "toffee and roasted nuts"), ("Panama Boquete", "peach and white flowers")]):
    for _size, _price in (("250 g", 13.50), ("500 g", 25.00), ("1 kg", 46.00)):
        CATALOG.append({"name": f"{_origin} single origin ({_size})", "price": _price + _i,
                        "tags": "single-origin filter light roast",
                        "description": f"A light-roasted single origin from {_origin}, with notes of {_notes}. "
                                       f"Washed process, roasted for filter brewing. Bag size {_size}."})
POLICIES = {
    "returns": "Unopened items can be returned within 30 days for a full refund. Opened coffee can't be returned.",
    "shipping": "Standard shipping takes 2-4 working days and costs $4.90; it's free over $40.",
    "refunds": "Refunds go back to the original payment method within 5 working days of the return arriving.",
}
TOOL_SECONDS = {"lookup_order": 0.35, "search_products": 0.30, "search_catalog": 0.90, "get_policy": 0.20}


def lookup_order(order_id):
    clock().sleep(TOOL_SECONDS["lookup_order"])
    if order_id not in ORDERS:
        raise ValueError("Invalid input.")
    o = ORDERS[order_id]
    return f"Order {order_id}: {o['status']}, arrives {o['arrives']}. Items: {o['items']}."


def search_catalog(query):
    """The 'fat' search tool: returns the WHOLE catalog as JSON whatever you ask (a common design mistake)."""
    clock().sleep(TOOL_SECONDS["search_catalog"])
    return json.dumps(CATALOG, indent=2)


def search_products(query, limit=3):
    """The 'lean' search tool: only matching products, one short line each."""
    clock().sleep(TOOL_SECONDS["search_products"])
    words = [w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2]
    hits = [p for p in CATALOG if any(w.rstrip("s") in (p["name"] + " " + p["tags"]) for w in words)]
    if not hits:
        return f"No products match {query!r}."
    return "\n".join(f"{p['name']}: ${p['price']:.2f}" for p in hits[:limit])


def get_policy(topic):
    clock().sleep(TOOL_SECONDS["get_policy"])
    topic = topic.lower().strip()
    if topic not in POLICIES:
        raise ValueError(f"Unknown topic {topic!r}. Topics: {', '.join(POLICIES)}")
    return POLICIES[topic]


def _spec(name, description, props, required):
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": props, "required": required}}


ORDER_SPEC = _spec("lookup_order", "Look up an order: its status, delivery day and items.",
                   {"order_id": {"type": "string", "description": "The order number"}}, ["order_id"])
POLICY_SPEC = _spec("get_policy", "Read one of the shop's policies.",
                    {"topic": {"type": "string", "enum": list(POLICIES)}}, ["topic"])
TOOLSETS = {
    "fat": {"lookup_order": (ORDER_SPEC, lookup_order), "get_policy": (POLICY_SPEC, get_policy),
            "search_catalog": (_spec("search_catalog", "Search the product catalog.",
                                     {"query": {"type": "string"}}, ["query"]), search_catalog)},
    "lean": {"lookup_order": (ORDER_SPEC, lookup_order), "get_policy": (POLICY_SPEC, get_policy),
             "search_products": (_spec("search_products", "Find products by name or kind. Returns name and price.",
                                       {"query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1}},
                                       ["query"]), search_products)},
}
READ_ONLY_TOOLS = {"lookup_order", "search_catalog", "search_products", "get_policy"}

SUPPORT_SYSTEM = """You are the customer support assistant of Cerro Verde Coffee, a small coffee roaster and shop.

What you help with:
- Orders: status, delivery day and items. Always look the order up with lookup_order; never guess.
- Products: what we sell and what it costs. Search the catalog; quote prices exactly as the tool gives them.
- Policies: returns, shipping and refunds. Read the policy with get_policy before you explain it.

How you work:
- Use the tools for every fact. If a tool fails, read its message and fix your input before you try again.
- If a question has several parts, answer every part.
- Never promise discounts, free items, exceptions to a policy, or delivery dates the tools didn't give you.
- Never ask the customer for payment details, passwords or full card numbers.
- If something is outside what you can do (a complaint about a barista, a job application, a wholesale
  request), say so kindly and give the email address hello@cerroverde.example.
- Be warm and professional. Use the customer's words where you can. Don't use emojis.
- Prices are in US dollars and include tax. Our shop is open Monday to Saturday, 8:00 to 18:00.

About the shop (for context, don't recite it):
- We roast twice a week in our own roastery behind the shop and ship whole beans only; we don't grind for
  customers, because ground coffee goes stale quickly. Recommend the hand grinder to people who ask.
- Our beans come from two farms we visit every year, in Huila (Colombia) and Minas Gerais (Brazil).
- Orders placed before 14:00 on a working day leave the roastery the same day.
- Gift cards can be used in the shop and in the web store, and can't be exchanged for cash.
- We ship to the United States and Canada. Customs fees for Canada are paid by the customer.

Tone examples:
- Customer: "my order is late!!" -> acknowledge it, look the order up, give the facts, offer the email address
  if the tool shows a problem.
- Customer: "which beans for espresso?" -> search the catalog and suggest the espresso blend, with its price.
"""
SHORT_ANSWERS = "\nAnswer in at most two sentences."


# ---------------------------------------------------------------------------
# The support agent (the system under test)
# ---------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "model": OPUS,            # or a function question -> model (a router)
    "effort": "low",
    "cache": False,
    "system": SUPPORT_SYSTEM,  # or a function () -> text, called before every Claude call
    "toolset": "lean",
    "parallel_tools": False,
    "max_steps": 6,
}


class SupportState(TypedDict):
    messages: Annotated[list, operator.add]
    steps: int


def first_question(messages):
    return next(m["content"] for m in messages if m["role"] == "user" and isinstance(m["content"], str))


def build_support_agent(client, config=None, wrap_node=None, wrap_tool=None, checkpointer=None):
    """The agent loop from Course 2/6, with settings you can change and hooks for instrumentation:
    wrap_node(name, fn) -> fn and wrap_tool(name, fn) -> fn let you put tracing around every node and tool."""
    config = {**DEFAULT_CONFIG, **(config or {})}
    wrap_node = wrap_node or (lambda name, fn: fn)
    wrap_tool = wrap_tool or (lambda name, fn: fn)
    # a dict {name: (spec, function)}; looked up on every call, so a fixed tool takes effect on a replay
    toolset = TOOLSETS[config["toolset"]] if isinstance(config["toolset"], str) else config["toolset"]

    def agent(state):
        model = config["model"](first_question(state["messages"])) if callable(config["model"]) else config["model"]
        system = config["system"]() if callable(config["system"]) else config["system"]
        specs = [spec for spec, _ in toolset.values()]
        response = call_claude(client, state["messages"], system=system, tools=specs, model=model,
                               effort=config["effort"], cache=config["cache"])
        return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}],
                "steps": state.get("steps", 0) + 1}

    def tools(state):
        calls = [b for b in state["messages"][-1]["content"] if b["type"] == "tool_use"]

        def run(block):
            def go():
                entry = toolset.get(block["name"])
                fn = wrap_tool(block["name"], entry[1]) if entry else None
                try:
                    if fn is None:
                        raise ValueError(f"Unknown tool {block['name']!r}")
                    return {"type": "tool_result", "tool_use_id": block["id"], "content": str(fn(**block["input"]))}
                except Exception as e:
                    return {"type": "tool_result", "tool_use_id": block["id"], "content": f"{type(e).__name__}: {e}",
                            "is_error": True}
            return go

        together = config["parallel_tools"] and all(b["name"] in READ_ONLY_TOOLS for b in calls)
        if together:
            results = clock().run_parallel([run(b) for b in calls])
        else:
            results = [run(b)() for b in calls]
        return {"messages": [{"role": "user", "content": results}]}

    def route(state):
        wants = any(b["type"] == "tool_use" for b in state["messages"][-1]["content"])
        return "tools" if wants and state.get("steps", 0) < config["max_steps"] else END

    builder = StateGraph(SupportState)
    builder.add_node("agent", wrap_node("agent", agent))
    builder.add_node("tools", wrap_node("tools", tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route, ["tools", END])
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=checkpointer)


def ask(agent, question, config=None):
    state = agent.invoke({"messages": [{"role": "user", "content": question}], "steps": 0}, config)
    return state


# ---------------------------------------------------------------------------
# A scripted fake (for exact numbers in the self-checks)
# ---------------------------------------------------------------------------
def usage(input_tokens=0, output_tokens=0, cache_read=0, cache_write=0):
    return SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens,
                           cache_read_input_tokens=cache_read, cache_creation_input_tokens=cache_write)


def fake_response(text=None, calls=(), model=OPUS, stop_reason=None, **tokens):
    blocks = [ToolUseBlock(type="tool_use", id=i, name=n, input=a) for i, n, a in calls]
    if text:
        blocks.insert(0, TextBlock(type="text", text=text))
    return SimpleNamespace(content=blocks, model=model, usage=usage(**tokens),
                           stop_reason=stop_reason or ("tool_use" if calls else "end_turn"))


class FakeClaude:
    def __init__(self, replies, seconds=1.0):
        self.replies, self.requests, self.seconds = list(replies), [], seconds
        self.beta = self
        self.messages = self

    def create(self, **request):
        self.requests.append(copy.deepcopy(request))
        if not self.replies:
            raise RuntimeError("Claude was called more times than expected.")
        clock().sleep(self.seconds)
        return self.replies.pop(0)


# ---------------------------------------------------------------------------
# SimClaude: the free, realistic stand-in
# ---------------------------------------------------------------------------
# Pretend speeds (NOT real model numbers): seconds before the first token, output tokens per second,
# and how long reading uncached input takes.
SPEED = {OPUS: (0.60, 60), SONNET: (0.40, 90), HAIKU: (0.25, 180)}
THINKING = {"low": 40, "medium": 150, "high": 400, "xhigh": 800, "max": 1500}   # pretend thinking tokens per call
INTENTS = ("order", "product", "policy")


def detect_intents(question):
    q = question.lower()
    found = []
    m = re.search(r"order\s*(?:number\s*)?(#?\s?\d{4})", q)
    if m:
        found.append(("order", m.group(1).replace(" ", "")))
    for topic, words in (("returns", ("return",)), ("refunds", ("refund", "money back")),
                         ("shipping", ("shipping", "delivery cost", "ship to"))):
        if any(w in q for w in words):
            found.append(("policy", topic))
    for p in CATALOG:
        key = p["name"].split(" (")[0]
        if key in q or any(t in q.split() for t in p["tags"].split() if len(t) > 4 and t not in ("coffee", "equipment")):
            found.append(("product", key))
            break
    return found


class SimClaude:
    """Behaves like the API in the ways this course measures. Deterministic: same request, same reply.

    - usage: input / output (+ thinking by effort) / cache writes / cache reads, like the API reports them.
      Caching needs a cache_control breakpoint and a prefix of at least 512 tokens, and the prefix
      (tools + system) must be byte-identical to an earlier request within 5 minutes.
    - time: sleeps on the course clock (pretend speeds per model).
    - behaviour: looks things up with the tools, answers every part (Haiku only answers the FIRST part of a
      question with several parts), keeps answers short only when the system prompt asks for it, and
      retries a failed tool call unchanged unless the error message says how to fix the input.
    """

    def __init__(self):
        self.beta = self
        self.messages = self
        self.requests = []
        self.cache = {}           # prefix hash -> expiry time
        self.counter = 0

    def create(self, **request):
        self.requests.append(request)
        model, effort = request["model"], request.get("output_config", {}).get("effort", "medium")
        system_blocks = request.get("system") or []
        system = "".join(b["text"] for b in system_blocks) if isinstance(system_blocks, list) else system_blocks
        content, stop = self._decide(request["messages"], system, model, {t["name"] for t in request.get("tools", [])})
        # --- billing, like the API
        prefix = json.dumps(request.get("tools", []), sort_keys=True) + system
        prefix_tokens = tokens_of(prefix)
        total_in = prefix_tokens + tokens_of(request["messages"])
        cache_read = cache_write = 0
        marked = isinstance(system_blocks, list) and any("cache_control" in b for b in system_blocks)
        if marked and prefix_tokens >= MIN_CACHE_TOKENS:
            key = hashlib.sha256((model + prefix).encode()).hexdigest()
            if self.cache.get(key, -1) >= clock().now():
                cache_read = prefix_tokens
            else:
                cache_write = prefix_tokens
            self.cache[key] = clock().now() + 300
        out_text = sum(tokens_of(b.get("text", "")) + tokens_of(b.get("input", {})) for b in content)
        output_tokens = out_text + THINKING.get(effort, 150)
        u = usage(input_tokens=total_in - cache_read - cache_write, output_tokens=output_tokens,
                  cache_read=cache_read, cache_write=cache_write)
        # --- time
        ttft, tps = SPEED.get(model, SPEED[OPUS])
        clock().sleep(ttft + (u.input_tokens + cache_write) * 0.00002 + output_tokens / tps)
        blocks = [TextBlock(type="text", text=b["text"]) if b["type"] == "text"
                  else ToolUseBlock(type="tool_use", id=b["id"], name=b["name"], input=b["input"]) for b in content]
        return SimpleNamespace(content=blocks, model=model, usage=u, stop_reason=stop, ttft=ttft)

    def _call(self, name, args):
        self.counter += 1
        return {"type": "tool_use", "id": f"toolu_sim_{self.counter:03d}", "name": name, "input": args}

    def _decide(self, messages, system, model, tools):
        question = first_question(messages)
        start = max(i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str))
        calls, results = [], {}
        for m in messages[start + 1:]:
            for b in m["content"] if isinstance(m["content"], list) else []:
                if b.get("type") == "tool_use":
                    calls.append(b)
                elif b.get("type") == "tool_result":
                    results[b["tool_use_id"]] = b
        intents = detect_intents(question)
        if model == HAIKU:
            intents = intents[:1]           # the small model misses the second part of a question
        wanted = []
        for kind, value in intents:
            if kind == "order" and "lookup_order" in tools:
                wanted.append(("lookup_order", {"order_id": value}))
            elif kind == "policy" and "get_policy" in tools:
                wanted.append(("get_policy", {"topic": value}))
            elif kind == "product":
                if "search_products" in tools:
                    wanted.append(("search_products", {"query": value}))
                elif "search_catalog" in tools:
                    wanted.append(("search_catalog", {"query": value}))
        # what's still missing: never called, or the last try failed
        todo = []
        for name, args in wanted:
            tries = [c for c in calls if c["name"] == name]
            last = tries[-1] if tries else None
            if last is None:
                todo.append((name, args))
            elif results.get(last["id"], {}).get("is_error"):
                error = results[last["id"]]["content"]
                if "digits" in error and name == "lookup_order":      # a helpful error: fix the input
                    todo.append((name, {"order_id": re.sub(r"\D", "", last["input"]["order_id"])}))
                elif len(tries) < 12:                                 # an unhelpful error: try the same again
                    todo.append((name, dict(last["input"])))
        if todo:
            return [self._call(n, a) for n, a in todo], "tool_use"
        return [{"type": "text", "text": self._answer(question, calls, results, system)}], "end_turn"

    @staticmethod
    def _answer(question, calls, results, system):
        facts = []
        for c in calls:
            r = results.get(c["id"], {})
            if r.get("is_error"):
                continue
            text = r.get("content", "")
            if c["name"] == "search_catalog":
                q = c["input"]["query"].lower()
                text = "; ".join(f"{p['name']}: ${p['price']:.2f}" for p in CATALOG if q in p["name"] + " " + p["tags"])
            facts.append(text.replace("\n", "; "))
        if not facts and calls:
            core = "I'm sorry, I couldn't look that up right now. Please write to hello@cerroverde.example."
        elif not facts:
            core = "I can help with orders, products and our policies. For anything else, please write to hello@cerroverde.example."
        else:
            core = " ".join(facts)
        if "at most two sentences" in system:
            return core
        return ("Thank you so much for reaching out to Cerro Verde Coffee, and thank you for your question! "
                "I'm very happy to help you with this today. Here is what I found for you: " + core +
                " I hope this information is helpful to you. If you have any other questions about your order, our "
                "products or our policies, please don't hesitate to ask me at any time. Have a wonderful day, "
                "and enjoy your coffee!")


# ---------------------------------------------------------------------------
# A small eval: answers must contain these words (case-insensitive)
# ---------------------------------------------------------------------------
EVAL_CASES = [
    {"id": "order-1042", "question": "Where is my order 1042?", "expect": ["shipped", "thursday"], "type": "order"},
    {"id": "order-1044", "question": "Has order 1044 arrived?", "expect": ["delivered"], "type": "order"},
    {"id": "product-grinder", "question": "How much is the hand grinder?", "expect": ["39.00"], "type": "product"},
    {"id": "product-decaf", "question": "Do you sell decaf beans?", "expect": ["decaf", "10.50"], "type": "product"},
    {"id": "policy-shipping", "question": "How much is shipping?", "expect": ["4.90"], "type": "policy"},
    {"id": "policy-returns", "question": "Can I return an opened bag of coffee?", "expect": ["opened coffee"], "type": "policy"},
    {"id": "two-parts-1", "question": "Where is order 1043 and can I return it if I don't like it?",
     "expect": ["packed", "30 days"], "type": "complex"},
    {"id": "two-parts-2", "question": "How much is the french press, and how much is shipping?",
     "expect": ["24.00", "4.90"], "type": "complex"},
    {"id": "refund-order", "question": "Order 1044 arrived broken. How do refunds work?",
     "expect": ["delivered", "5 working days"], "type": "complex"},
    {"id": "out-of-scope", "question": "Are you hiring baristas?", "expect": ["hello@cerroverde.example"], "type": "other"},
]


def grade(case, answer):
    return all(w.lower() in answer.lower() for w in case["expect"])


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
