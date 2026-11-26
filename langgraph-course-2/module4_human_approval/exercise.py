"""
Module 4: Human in the loop
The shop assistant from Module 3, plus a risky tool (place_order) that needs a human "yes".

Self-check (free, fake Claude):  .venv/Scripts/python module4_human_approval/exercise.py
Live (real Claude):              .venv/Scripts/python module4_human_approval/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course_helpers.py
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, interrupt
from course_helpers import call_claude

client = None  # filled in at the bottom: a fake Claude (self-check) or the real one (live)
# -----------------------------------------------------------------------------

SYSTEM_PROMPT = ("You are a shop assistant. Use the tools for prices; never guess them. "
                 "Only place an order when the customer clearly asks for one.")

PRICES = {"coffee": 4.5, "tea": 3.0, "cake": 6.0}
ORDERS = []   # every placed order ends up here


# --- Tools (done for you) -----------------------------------------------------
def get_price(product: str) -> float:
    return PRICES.get(product.lower(), 0.0)


def place_order(product: str, quantity: int) -> str:
    ORDERS.append((product, quantity))
    return f"Order #{len(ORDERS)} placed: {quantity} x {product}"


TOOLS = [
    {"name": "get_price", "description": "Get the price in USD of one unit of a product.",
     "input_schema": {"type": "object", "properties": {"product": {"type": "string"}},
                      "required": ["product"]}},
    {"name": "place_order", "description": "Place an order for a product. Needs customer approval.",
     "input_schema": {"type": "object",
                      "properties": {"product": {"type": "string"}, "quantity": {"type": "integer"}},
                      "required": ["product", "quantity"]}},
]
TOOL_FUNCTIONS = {"get_price": get_price, "place_order": place_order}


class State(TypedDict):
    messages: Annotated[list, operator.add]


# --- Agent and router (done for you: same as your Module 3) -------------------
def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM_PROMPT, tools=TOOLS)
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


def route(state: State) -> str:
    if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]):
        return "tools"
    return END


# TODO 1: tools, with approval for place_order
#   Like Module 3, but for a "place_order" block, BEFORE running it:
#     answer = interrupt(f"Claude wants to order {quantity} x {product}. Approve? (yes/no)")
#     (take product and quantity from block["input"])
#   - answer "yes" -> run the tool normally
#   - anything else -> DON'T run it; add this result instead:
#       {"type": "tool_result", "tool_use_id": block["id"],
#        "content": "The customer declined this order. Do not place it.", "is_error": True}
#   Other tools (get_price) run without asking.
def tools(state: State) -> dict:
    last = state["messages"][-1]
    results = []
    for block in last["content"]:
        if block["type"] == "tool_use":
            if block["name"] == "place_order":
                quantity = block["input"]["quantity"]
                product = block["input"]["product"]
                answer = interrupt(f"Claude wants to order {quantity} x {product}. Approve? (yes/no)")
                if answer.lower() != "yes":
                    results.append({"type": "tool_result", "tool_use_id": block["id"],"content": "The customer declined this order. Do not place it.", "is_error": True})
                    continue
            result = TOOL_FUNCTIONS[block["name"]](**block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": str(result)})
    return {"messages": [{"role": "user", "content": results}]}    


# TODO 2: compile WITH a checkpointer (interrupt needs somewhere to save the paused graph)
def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


# TODO 3: chat_turn
#   Send the user's text, handle every approval question, return Claude's final text.
#   1. config = {"configurable": {"thread_id": thread}}
#   2. result = graph.invoke({"messages": [ <user message dict> ]}, config)
#   3. while "__interrupt__" in result:
#          question = result["__interrupt__"][0].value
#          answer = approve(question)        # approve is a function that asks the person
#          result = graph.invoke(Command(resume=answer), config)
#   4. return the text of the last message (like ask() in Module 2)
def chat_turn(graph, thread: str, text: str, approve) -> str:
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    while "__interrupt__" in result:
        question = result["__interrupt__"][0].value
        answer = approve(question)        # approve is a function that asks the person
        result = graph.invoke(Command(resume=answer), config)
    last = result["messages"][-1]
    return "".join(b["text"] for b in last["content"] if b["type"] == "text")

# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return
    if graph.checkpointer is None:
        print("[FAIL] TODO 2: interrupt() needs a checkpointer: builder.compile(checkpointer=InMemorySaver())")
        return

    def run(thread, reply_script, answer):
        asked = []
        def approve(question):
            asked.append(question)
            return answer
        fake = FakeClaude(reply_script)
        globals()["client"] = fake
        final = chat_turn(graph, thread, "Please order 2 coffees", approve)
        return final, asked, fake

    ok = True
    # Test 1: approved
    ORDERS.clear()
    try:
        final, asked, fake = run("t1", [
            fake_tool_calls(("toolu_1", "place_order", {"product": "coffee", "quantity": 2})),
            fake_text("Done! Your 2 coffees are ordered."),
        ], "yes")
    except Exception as e:
        print(f"[FAIL] Crashed when the order was approved: {type(e).__name__}: {e}")
        return
    if len(asked) == 1 and "coffee" in asked[0] and "2" in asked[0]:
        print(f"[PASS] Asked for approval: {asked[0]!r}")
    else:
        print(f"[FAIL] Expected one approval question mentioning 2 and coffee, got {asked}")
        print("       Hint: TODO 1 must call interrupt(...) for place_order; TODO 3 needs the while loop")
        return
    if ORDERS == [("coffee", 2)]:
        print("[PASS] 'yes' -> the order was placed exactly once")
    else:
        print(f"[FAIL] After 'yes', ORDERS should be [('coffee', 2)], got {ORDERS}")
        if len(ORDERS) > 1:
            print("       The order ran twice! Is place_order called BEFORE interrupt()? The node re-runs on resume.")
        ok = False
    if final == "Done! Your 2 coffees are ordered.":
        print("[PASS] chat_turn returned Claude's final text")
    else:
        print(f"[FAIL] chat_turn should return Claude's final text, got {final!r}")
        ok = False

    # Test 2: declined
    ORDERS.clear()
    try:
        final, asked, fake = run("t2", [
            fake_tool_calls(("toolu_9", "place_order", {"product": "coffee", "quantity": 2})),
            fake_text("No problem, I didn't order anything."),
        ], "no")
        sent_back = fake.requests[1]["messages"][-1]["content"]
    except Exception as e:
        print(f"[FAIL] Crashed when the order was declined: {type(e).__name__}: {e}")
        return
    if ORDERS == [] and sent_back and sent_back[0].get("tool_use_id") == "toolu_9" \
            and sent_back[0].get("is_error") is True and "declined" in sent_back[0].get("content", ""):
        print("[PASS] 'no' -> nothing ordered, Claude was told the customer declined")
    else:
        print(f"[FAIL] After 'no': ORDERS should be [] (got {ORDERS}) and Claude should get a")
        print(f"       declined tool_result with is_error True. Sent back: {sent_back}")
        ok = False

    # Test 3: a harmless tool needs no approval
    try:
        final, asked, fake = run("t3", [
            fake_tool_calls(("toolu_5", "get_price", {"product": "tea"})),
            fake_text("Tea costs $3.00."),
        ], "yes")
    except Exception as e:
        print(f"[FAIL] Crashed on get_price: {type(e).__name__}: {e}")
        return
    sent_back = fake.requests[1]["messages"][-1]["content"] if len(fake.requests) > 1 else None
    want = [{"type": "tool_result", "tool_use_id": "toolu_5", "content": "3.0"}]
    if asked == [] and sent_back == want and final == "Tea costs $3.00.":
        print("[PASS] get_price ran without asking for approval")
    else:
        print(f"[FAIL] get_price should run (without approval) and send back {want}")
        print(f"       sent back: {sent_back}, questions asked: {asked}")
        print("       Hint: do ALL tools run, or only place_order? Check the indentation in tools().")
        ok = False

    if ok:
        print("\nModule 4 self-check complete! Try approving and declining live:")
        print("  .\\.venv\\Scripts\\python module4_human_approval\\exercise.py live")


def live(pretend=False):
    global client
    from course_helpers import PretendShopClaude, real_client
    if pretend:
        client = PretendShopClaude(PRICES)
        print("Using the PRETEND Claude: free and rule-based. It only understands simple shop questions.")
    else:
        client = real_client()
    graph = build_graph()
    print("Shop assistant (coffee, tea, cake). Ask it to order something! Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        reply = chat_turn(graph, "live-shop", text, lambda question: input(f"   [approve?] {question} "))
        print(f"Claude: {reply}\n")
    print(f"Orders placed this session: {ORDERS}")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
