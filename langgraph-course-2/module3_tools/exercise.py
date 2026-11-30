"""
Module 3: Tools, the agent loop
Build:
                 +--------------+
                 v              |
    START --> agent --------> tools
                 |
                 +--> END   (Claude answered without asking for a tool)

Self-check (free, fake Claude):  .venv/Scripts/python module3_tools/exercise.py
Live (real Claude):              .venv/Scripts/python module3_tools/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course_helpers.py
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from course_helpers import call_claude

client = None  # filled in at the bottom: a fake Claude (self-check) or the real one (live)
# -----------------------------------------------------------------------------

SYSTEM_PROMPT = "You are a shop assistant. Use the tools for prices and math; never guess them."

PRICES = {"coffee": 4.5, "tea": 3.0, "cake": 6.0}


# --- The tools: plain Python functions ---------------------------------------
def get_price(product: str) -> float:
    return PRICES.get(product.lower(), 0.0)


def multiply(a: float, b: float) -> float:
    return a * b


def list_products() -> str:      # Bonus 3: no inputs, returns the product names
    return ", ".join(PRICES)       # looping over a dict gives its keys: "coffee, tea, cake"


# --- The tool descriptions Claude reads ---------------------------------------
GET_PRICE_TOOL = {   # done for you: use it as your example
    "name": "get_price",
    "description": "Get the price in USD of one unit of a product.",
    "input_schema": {
        "type": "object",
        "properties": {
            "product": {"type": "string", "description": "Product name, e.g. coffee"},
        },
        "required": ["product"],
    },
}

# TODO 1: describe the multiply tool, like GET_PRICE_TOOL above.
#   name: "multiply"
#   description: something like "Multiply two numbers."
#   inputs: "a" and "b", both {"type": "number"}, both required
MULTIPLY_TOOL = {   
    "name": "multiply",
    "description": "Multiply the price times the amount of products",
    "input_schema": {
        "type": "object",
        "properties": {
            "a": {"type": "number", "description": "Units of product"},
            "b": {"type": "number", "description": "Price of product"},
        },
        "required": ["a","b"],
    },
}

# Bonus 3: a tool with NO inputs still needs an input_schema, just with empty properties
LIST_TOOL = {
    "name": "list_products",
    "description": "List the names of all products the shop sells.",
    "input_schema": {
        "type": "object",
        "properties": {},
    },
}

TOOLS = [GET_PRICE_TOOL, MULTIPLY_TOOL, LIST_TOOL]
TOOL_FUNCTIONS = {"get_price": get_price, "multiply": multiply, "list_products": list_products}


class State(TypedDict):
    messages: Annotated[list, operator.add]


# TODO 2: agent
#   Same as Module 2's chatbot, but also pass tools=TOOLS to call_claude.
def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM_PROMPT, tools=TOOLS)
    return {"messages": [{"role": "assistant",
                          "content": [b.to_dict() for b in response.content]}]}

# TODO 3: tools
#   Look at the LAST message (Claude's). For every block with type "tool_use":
#     - run it:   result = TOOL_FUNCTIONS[block["name"]](**block["input"])
#     - make a result dict:
#         {"type": "tool_result", "tool_use_id": block["id"], "content": str(result)}
#   Return ONE user message with ALL the results:
#     {"messages": [{"role": "user", "content": results}]}
def tools(state: State) -> dict:
    last = state["messages"][-1]
    results = []
    for block in last["content"]:
        if block["type"] == "tool_use":
            result = TOOL_FUNCTIONS[block["name"]](**block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": str(result)})
    return {"messages": [{"role": "user", "content": results}]}    


# TODO 4: route
#   If Claude's last message contains a "tool_use" block -> return "tools"
#   Otherwise -> return END
def route(state: State) -> str:
    last = state["messages"][-1]
    if any(block["type"] == "tool_use" for block in last["content"]):
        return "tools"
    return END

# TODO 5: build the graph:
#   START -> agent,  conditional edge from agent using route,  tools -> agent
def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    graph = builder.compile()
    return graph


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def _final_text(result):
    return "".join(b["text"] for b in result["messages"][-1]["content"] if b["type"] == "text")


def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path

    ok = True
    names = sorted(t.get("name", "?") for t in TOOLS)
    schema = MULTIPLY_TOOL.get("input_schema", {})
    if (MULTIPLY_TOOL.get("name") == "multiply" and MULTIPLY_TOOL.get("description")
            and set(schema.get("properties", {})) == {"a", "b"}
            and sorted(schema.get("required", [])) == ["a", "b"]
            and all(p.get("type") == "number" for p in schema["properties"].values())):
        print("[PASS] TODO 1: multiply tool is described correctly")
    else:
        print(f"[FAIL] TODO 1: multiply tool description is incomplete: {MULTIPLY_TOOL}")
        print("       Needs name, description, and input_schema with number inputs a and b, both required")
        return

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return

    # Test A: one tool, then a second tool, then the answer
    def script_a():
        return FakeClaude([
            fake_tool_calls(("toolu_1", "get_price", {"product": "coffee"})),
            fake_tool_calls(("toolu_2", "multiply", {"a": 4.5, "b": 3})),
            fake_text("3 coffees cost $13.50."),
        ])

    question = {"messages": [{"role": "user", "content": "How much do 3 coffees cost?"}]}
    try:
        client = script_a()
        path = node_path(graph, question)          # run once to record the path...
        client = fake = script_a()
        result = graph.invoke(question)            # ...and once to inspect requests and result
    except Exception as e:
        print(f"[FAIL] The agent crashed: {type(e).__name__}: {e}")
        return

    expected_path = ["agent", "tools", "agent", "tools", "agent"]
    if path == expected_path:
        print(f"[PASS] The loop ran: {' -> '.join(path)} -> END")
    else:
        print(f"[FAIL] Expected path {' -> '.join(expected_path)}, got {' -> '.join(path) or '(nothing)'}")
        print("       Hint: check route (TODO 4) and the edges (TODO 5)")
        return

    if all({"get_price", "multiply"} <= {t["name"] for t in r.get("tools", [])} for r in fake.requests):
        print("[PASS] agent sent the tools to Claude every time")
    else:
        print("[FAIL] agent must pass tools=TOOLS to call_claude")
        ok = False

    def last_results(request):
        return request["messages"][-1]["content"] if request.get("messages") else None

    want_2 = [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "4.5"}]
    want_3 = [{"type": "tool_result", "tool_use_id": "toolu_2", "content": "13.5"}]
    if last_results(fake.requests[1]) == want_2 and last_results(fake.requests[2]) == want_3:
        print("[PASS] tools ran get_price and multiply and sent back the results with matching ids")
    else:
        print("[FAIL] tool results sent back to Claude are wrong")
        print(f"       expected {want_2} then {want_3}")
        print(f"       got      {last_results(fake.requests[1])} then {last_results(fake.requests[2])}")
        ok = False

    if _final_text(result) == "3 coffees cost $13.50.":
        print("[PASS] Final answer: 3 coffees cost $13.50.")
    else:
        print(f"[FAIL] Final answer should be Claude's last text, got {_final_text(result)!r}")
        ok = False

    # Test B: two tools requested in ONE reply
    client = fake = FakeClaude([
        fake_tool_calls(("toolu_a", "get_price", {"product": "tea"}),
                        ("toolu_b", "get_price", {"product": "cake"})),
        fake_text("Tea is $3.00 and cake is $6.00."),
    ])
    try:
        graph.invoke({"messages": [{"role": "user", "content": "Price of tea and cake?"}]})
        sent_back = last_results(fake.requests[1])
    except Exception as e:
        print(f"[FAIL] Two tools at once crashed: {type(e).__name__}: {e}")
        return
    want = [{"type": "tool_result", "tool_use_id": "toolu_a", "content": "3.0"},
            {"type": "tool_result", "tool_use_id": "toolu_b", "content": "6.0"}]
    if sent_back == want:
        print("[PASS] Two tool requests in one reply -> both results in ONE message")
    else:
        print(f"[FAIL] Two tools at once: expected {want}\n       got {sent_back}")
        print("       Hint: loop over ALL tool_use blocks and return all results in one user message")
        ok = False

    if ok:
        print("\nModule 3 self-check complete! You built an AI agent. Try it live:")
        print("  .\\.venv\\Scripts\\python module3_tools\\exercise.py live")


def live(pretend=False):
    global client
    from course_helpers import PretendShopClaude, real_client
    if pretend:
        client = PretendShopClaude(PRICES)
        print("Using the PRETEND Claude: free and rule-based. It only understands simple shop questions.")
    else:
        client = real_client()
    graph = build_graph()
    print("Ask the shop assistant (we sell coffee, tea and cake). Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        result = None
        for step in graph.stream({"messages": [{"role": "user", "content": text}]}, stream_mode="values"):
            result = step
            last = step["messages"][-1]
            for block in last["content"] if isinstance(last["content"], list) else []:
                if block.get("type") == "tool_use":
                    print(f"   [Claude asks to run {block['name']}({block['input']})]")
                elif block.get("type") == "tool_result":
                    print(f"   [tool returned {block['content']}]")
        print(f"Claude: {_final_text(result)}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
