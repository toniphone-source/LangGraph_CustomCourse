"""
SOLUTION: Module 2, decisions (conditional edges)
"""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    message: str
    department: str
    reply: str


def classify(state: State) -> dict:
    text = state["message"].lower()
    if "refund" in text or "invoice" in text or "payment" in text:
        return {"department": "billing"}
    elif "error" in text or "crash" in text or "bug" in text:
        return {"department": "tech"}
    else:
        return {"department": "general"}


def billing(state: State) -> dict:
    return {"reply": "Billing team: we'll review your payment within 24 hours."}


def tech(state: State) -> dict:
    return {"reply": "Tech team: please try restarting the app; we're looking into it."}


def general(state: State) -> dict:
    return {"reply": "Support team: thanks for reaching out, we'll get back to you soon."}


def route(state: State) -> str:
    # The department names were chosen to match the node names, so we can return it directly.
    return state["department"]


def build_graph():
    builder = StateGraph(State)

    builder.add_node("classify", classify)
    builder.add_node("billing", billing)
    builder.add_node("tech", tech)
    builder.add_node("general", general)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", route)
    builder.add_edge("billing", END)
    builder.add_edge("tech", END)
    builder.add_edge("general", END)

    return builder.compile()


# ---------------------------------------------------------------------------
# Self-check: don't edit below this line. Run the file to test your work.
# ---------------------------------------------------------------------------
TESTS = [
    ("I want a REFUND for my order", "billing", "Billing team:"),
    ("My invoice is wrong", "billing", "Billing team:"),
    ("The app shows an error when I log in", "tech", "Tech team:"),
    ("It crashed again!!", "tech", "Tech team:"),
    ("What are your opening hours?", "general", "Support team:"),
]


def check():
    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        print("       Hint: check TODO 4 (nodes) and TODO 5 (edges)")
        return

    all_ok = True
    for message, expected_dept, expected_start in TESTS:
        try:
            path = []
            for step in graph.stream({"message": message}, stream_mode="updates"):
                path.extend(step.keys())
            result = graph.invoke({"message": message})
        except Exception as e:
            print(f"[FAIL] {message!r} crashed the graph: {type(e).__name__}: {e}")
            print("       Hint: read the error text above first. If it names a node, check that")
            print("       route() returns exactly 'billing', 'tech' or 'general'.")
            all_ok = False
            continue

        dept = result.get("department")
        reply = result.get("reply") or ""
        if dept == expected_dept and reply.startswith(expected_start) and path == ["classify", expected_dept]:
            print(f"[PASS] {message!r:42} -> {' -> '.join(path)}")
        else:
            print(f"[FAIL] {message!r}")
            print(f"       expected path: classify -> {expected_dept}, reply starting with {expected_start!r}")
            print(f"       got path:      {' -> '.join(path)}, department={dept!r}, reply={reply!r}")
            all_ok = False

    if all_ok:
        print("\nModule 2 complete! Your graph can make decisions.")
        print("Bonus 2: add a 'sales' department for messages with 'price' or 'buy'.")


if __name__ == "__main__":
    check()
