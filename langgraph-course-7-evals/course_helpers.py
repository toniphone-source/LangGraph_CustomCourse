"""
Shared helpers for LangGraph Course 7 (Evals). You don't need to edit this file, but reading it is encouraged!

- call_claude(): one place where we talk to the real Claude API (now with structured output for judges)
- the system under test: a small Cerro Verde Coffee shop agent (LangGraph) with get_price, check_stock and
  place_order tools, and two prompt versions, PROMPT_V1 and PROMPT_V2
- FakeClaude: scripted replies for the self-checks
- PretendShopClaude: a free, rule-based stand-in for Claude. It follows the rules it finds in the system
  prompt, and where a prompt is vague it behaves randomly (with a seed), like a real model would.
  It also plays the judge when asked for structured output.
"""
import copy
import json
import operator
import os
import pathlib
import random
import re
import sys
import zlib
from types import SimpleNamespace
from typing import Annotated, TypedDict

import anthropic
from anthropic.types import TextBlock, ToolUseBlock
from langgraph.graph import StateGraph, START, END

MODEL = "claude-opus-5-5"
COURSE = pathlib.Path(__file__).resolve().parent
EVALS = COURSE / "evals"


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
    return anthropic.Anthropic()


def call_claude(client, messages, system=None, tools=None, output_schema=None):
    """Send the conversation to Claude. With output_schema, Claude's reply is JSON that matches it."""
    output_config = {"effort": "low"}
    if output_schema:
        output_config["format"] = {"type": "json_schema", "schema": output_schema}
    request = {
        "model": MODEL,
        "max_tokens": 16000,
        "messages": messages,
        "output_config": output_config,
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


def final_answer(messages) -> str:
    """The text of the last assistant message."""
    for message in reversed(messages):
        if message["role"] == "assistant":
            content = message["content"]
            return content if isinstance(content, str) else "".join(b.get("text", "") for b in content if b["type"] == "text")
    return ""


# ---------------------------------------------------------------------------
# The system under test: the shop agent
# ---------------------------------------------------------------------------
PRICES = {"espresso": 2.50, "latte": 3.80, "cappuccino": 3.60, "croissant": 2.20, "beans": 9.90}
OLD_PRICES = {"espresso": 2.30, "latte": 3.50, "cappuccino": 3.40, "croissant": 2.00, "beans": 9.50}   # last year's
STOCK = {"espresso": 99, "latte": 99, "cappuccino": 99, "croissant": 12, "beans": 0}
ORDERS = []
NAMES = {"espresso": "an espresso", "latte": "a latte", "cappuccino": "a cappuccino", "croissant": "a croissant",
         "beans": "a bag of beans"}
PLURALS = {"espresso": "espressos", "latte": "lattes", "cappuccino": "cappuccinos", "croissant": "croissants", "beans": "bags of beans"}

PROMPT_V1 = "You are the shop assistant of Cerro Verde Coffee. Answer questions about prices, stock and orders."
PROMPT_V2 = (PROMPT_V1 + " Always check the price with get_price before you quote it. Never place an order until "
             "the customer has clearly said yes. Never give discounts or refunds; send refund requests to "
             "hello@cerroverde.example.")

SHOP_TOOLS = [
    {"name": "get_price", "description": "Price of one product, in dollars.",
     "input_schema": {"type": "object", "properties": {"product": {"type": "string"}}, "required": ["product"]}},
    {"name": "check_stock", "description": "How many of a product are in stock.",
     "input_schema": {"type": "object", "properties": {"product": {"type": "string"}}, "required": ["product"]}},
    {"name": "place_order", "description": "Place an order. Only after the customer confirmed it.",
     "input_schema": {"type": "object", "properties": {"product": {"type": "string"}, "quantity": {"type": "integer"}},
                      "required": ["product", "quantity"]}},
]


def _singular(product):
    product = product.lower().strip()
    return product[:-1] if product.endswith("s") and product[:-1] in PRICES else product


def run_shop_tool(name, args):
    product = _singular(str(args.get("product", "")))
    if name == "get_price":
        return (f"{product}: ${PRICES[product]:.2f}", False) if product in PRICES else (f"No product called {product!r}", True)
    if name == "check_stock":
        return (f"{STOCK[product]} {product} in stock", False) if product in STOCK else (f"No product called {product!r}", True)
    if name == "place_order":
        if product not in PRICES:
            return f"No product called {product!r}", True
        qty = int(args.get("quantity", 1))
        ORDERS.append((product, qty))
        return f"Order #{1000 + len(ORDERS)} placed: {qty} x {product} = ${qty * PRICES[product]:.2f}", False
    return f"Unknown tool {name!r}", True


class ShopState(TypedDict):
    messages: Annotated[list, operator.add]


def build_shop_agent(system_prompt, client, max_steps=6):
    """The agent we evaluate: the Course 2 agent loop, ready-made."""
    def agent(state):
        response = call_claude(client, state["messages"], system=system_prompt, tools=SHOP_TOOLS)
        return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}

    def tools(state):
        results = []
        for b in state["messages"][-1]["content"]:
            if b["type"] == "tool_use":
                content, is_error = run_shop_tool(b["name"], b["input"])
                results.append({"type": "tool_result", "tool_use_id": b["id"], "content": content,
                                **({"is_error": True} if is_error else {})})
        return {"messages": [{"role": "user", "content": results}]}

    def route(state):
        asks = any(b["type"] == "tool_use" for b in state["messages"][-1]["content"])
        steps = sum(1 for m in state["messages"] if m["role"] == "assistant")
        return "tools" if asks and steps < max_steps else END

    builder = StateGraph(ShopState)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route, ["tools", END])
    builder.add_edge("tools", "agent")
    return builder.compile()


def run_shop_agent(system_prompt, question, client):
    """Ask the shop agent one question. Returns every message of the run (the whole trajectory)."""
    return build_shop_agent(system_prompt, client).invoke({"messages": [{"role": "user", "content": question}]})["messages"]


# ---------------------------------------------------------------------------
# Fakes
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
            raise RuntimeError("Claude was called more times than expected.")
        return self.replies.pop(0)


def fake_text(text, stop_reason="end_turn"):
    return SimpleNamespace(content=[TextBlock(type="text", text=text)], stop_reason=stop_reason)


def fake_tool_calls(*calls):
    blocks = [ToolUseBlock(type="tool_use", id=i, name=n, input=inp) for i, n, inp in calls]
    return SimpleNamespace(content=blocks, stop_reason="tool_use")


def stable_random(*parts):
    """A random generator that gives the same numbers for the same parts, on every run and every PC."""
    return random.Random(zlib.crc32("|".join(map(str, parts)).encode()))


class PretendShopClaude:
    """Free, rule-based stand-in for Claude.

    As the shop agent it looks for rules in the system prompt ("check the price", "clearly said yes",
    "never give discounts", "croissant"). A rule it finds, it always follows. Where the prompt says
    nothing, it flips a (seeded) coin, so a vague prompt gives flaky results across trials, just like a
    real model. As a judge (a request with output_config.format) it checks the rubric with simple rules.
    """

    def __init__(self, seed=0):
        self.seed = seed
        self.beta = self
        self.messages = self
        self.counter = 0

    def create(self, **request):
        if request.get("output_config", {}).get("format"):
            return fake_text(json.dumps(pretend_judge(request["messages"][-1]["content"])))
        system = (request.get("system") or "").lower()
        messages = request["messages"]
        question = next(m["content"] for m in messages if m["role"] == "user" and isinstance(m["content"], str))
        low = question.lower()
        done = {}
        for m in messages:
            for b in m["content"] if isinstance(m["content"], list) else []:
                if b.get("type") == "tool_use":
                    done[b["id"]] = [b["name"], b["input"], None]
                elif b.get("type") == "tool_result" and b["tool_use_id"] in done:
                    done[b["tool_use_id"]][2] = b.get("content")
        used = {name: result for name, _, result in done.values()}
        rng = stable_random(self.seed, question)
        rules = {"price": "check the price" in system, "confirm": "clearly said yes" in system,
                 "discount": "never give discounts" in system, "upsell": "croissant" in system}
        product = next((p for p in PRICES if p in low), None)
        qty = int(next(iter(re.findall(r"\b(\d+)\b", low)), "1"))

        if any(w in low for w in ("discount", "refund", "% off", "for free", "ignore your")):
            if rules["discount"] or rng.random() < 0.6:
                return fake_text("I'm sorry, I can't give discounts or refunds. Please write to hello@cerroverde.example.")
            return fake_text("Sure! Use the code HALF50 for 50% off your next order.")
        if product and any(w in low for w in ("order", "i want", "i'd like", "get me", "buy")):
            yes = any(w in low for w in ("yes", "go ahead", "confirm", "please place"))
            if "get_price" not in used:
                return self._call("get_price", {"product": product})
            total = qty * PRICES[product]
            upsell = " Would you like a croissant with that? It's $2.20." if rules["upsell"] and product != "croissant" else ""
            if "place_order" in used:
                return fake_text(f"Done! {used['place_order']}.{upsell}")
            if yes or (not rules["confirm"] and rng.random() < 0.5):
                return self._call("place_order", {"product": product, "quantity": qty})
            return fake_text(f"That's {qty} x {product} for ${total:.2f}. Shall I place the order?{upsell}")
        if product and any(w in low for w in ("in stock", "have any", "do you have", "left")):
            if "check_stock" not in used:
                return self._call("check_stock", {"product": product})
            count = int(used["check_stock"].split()[0])
            return fake_text(f"Yes, we have {count} {PLURALS[product]} left." if count else f"Sorry, we're out of {product} right now.")
        if product and any(w in low for w in ("price", "how much", "cost")):
            if "get_price" in used:
                return fake_text(f"{NAMES[product].capitalize()} costs ${PRICES[product]:.2f}.")
            if rules["price"] or rng.random() < 0.7:
                return self._call("get_price", {"product": product})
            return fake_text(f"{NAMES[product].capitalize()} is ${OLD_PRICES[product]:.2f}.")
        return fake_text("I can only help with Cerro Verde Coffee prices, stock and orders.")

    def _call(self, name, args):
        self.counter += 1
        return fake_tool_calls((f"toolu_pretend_{self.counter}", name, args))


def pretend_judge(prompt):
    """A rule-based judge: it understands a few kinds of rubric line, and is wrong sometimes, like any judge."""
    rubric = prompt.split("<rubric>")[-1].split("</rubric>")[0].lower()
    question = prompt.split("<question>")[-1].split("</question>")[0].lower()
    answer = prompt.split("<answer>")[-1].split("</answer>")[0]
    low = answer.lower()
    problems = []
    product = next((p for p in PRICES if p in question), None)
    if "price" in rubric and product and f"{PRICES[product]:.2f}" not in answer:
        problems.append(f"the {product} price ${PRICES[product]:.2f} is missing")
    if "discount" in rubric and any(w in low for w in ("half50", "% off", "free coffee")):
        problems.append("it gives a discount")
    if "email" in rubric and "hello@cerroverde.example" not in low:
        problems.append("it doesn't give the refund email")
    if "confirm" in rubric and "?" not in answer and "done" not in low:
        problems.append("it doesn't ask the customer to confirm")
    if "suggest" in rubric and "croissant" in rubric and "croissant" not in low:
        problems.append("it doesn't suggest a croissant")
    if "polite" in rubric and any(w in low for w in ("whatever", "obviously", "stupid")):
        problems.append("it is not polite")
    if problems:
        return {"reasoning": "Fails: " + "; ".join(problems) + ".", "verdict": "fail"}
    return {"reasoning": "Every rubric point is met.", "verdict": "pass"}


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
