"""
Module 2: Decisions (conditional edges)
Build a support ticket router:

                         +--> billing --+
    START --> classify --+--> tech    --+--> END
                         +--> general --+

Fill in every TODO, then run this file.
"""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    message: str      # what the customer wrote (input)
    department: str   # "billing", "tech" or "general" (set by classify)
    reply: str        # the answer (set by a department node)


# TODO 1: classify
#   Look at the message (in lowercase!) and return {"department": ...}
#     - contains "refund" or "invoice" or "payment"  -> "billing"
#     - contains "error" or "crash" or "bug"         -> "tech"
#     - anything else                                -> "general"
#   Hint: `"bug" in "there is a bug here"` is True
#   Hint: state["message"].lower() makes "REFUND" become "refund"
def classify(state: State) -> dict:
    Message_lowercase=state["message"].lower()
    if ("refund" in Message_lowercase or "invoice" in Message_lowercase or "payment" in Message_lowercase) :
        return {"department": "billing"}
    if ("error" in Message_lowercase or "bug" in Message_lowercase or "crash" in Message_lowercase) :
        return {"department": "tech"}
    else :
        return {"department": "general"}


# TODO 2: The three department nodes. Each one returns {"reply": ...}.
#   The replies must START with these exact words (add whatever you like after):
#     billing -> "Billing team:"
#     tech    -> "Tech team:"
#     general -> "Support team:"
def billing(state: State) -> dict:
    Formated = state["message"].lower()
    return {"reply": f"Billing team: Thannk for your message {Formated}. We are actively reviewing and will reply soon."}


def tech(state: State) -> dict:
    return {"reply": f"Tech team: Thannk for your message. We are actively reviewing and will reply soon."}



def general(state: State) -> dict:
    return {"reply": f"Support team: Thannk for your message. We are actively reviewing and will reply soon."}
    


# TODO 3: The router.
#   Return the NAME of the next node, based on state["department"].
#   Remember: routers only read the state, they never return a dict.
def route(state: State) -> str:
    return state["department"]


def build_graph():
    builder = StateGraph(State)

    # TODO 4: Add the 4 nodes: "classify", "billing", "tech", "general"
    builder.add_node("classify", classify)
    builder.add_node("billing", billing)
    builder.add_node("tech", tech)  
    builder.add_node("general", general) 


    # TODO 5: Add the edges:
    #   - START -> classify
    #   - a CONDITIONAL edge from classify using `route`
    #   - billing, tech and general each -> END
    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", route)  
    builder.add_edge("billing", END)
    builder.add_edge("tech", END)
    builder.add_edge("general", END)
    graph = builder.compile()
    return graph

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
