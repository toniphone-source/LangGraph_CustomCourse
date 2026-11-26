"""
SOLUTION: Module 1, your first graph
"""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    name: str
    greeting: str
    loud: bool


def make_greeting(state: State) -> dict:
    name = state["name"].capitalize()
    return {"greeting": f"Hello, {name}!"}


def shout(state: State) -> dict:
    return {"greeting": state["greeting"].upper(), "loud": True}


def build_graph():
    builder = StateGraph(State)

    builder.add_node("make_greeting", make_greeting)
    builder.add_node("shout", shout)

    builder.add_edge(START, "make_greeting")
    builder.add_edge("make_greeting", "shout")
    builder.add_edge("shout", END)

    return builder.compile()


# ---------------------------------------------------------------------------
# Self-check: don't edit below this line. Run the file to test your work.
# ---------------------------------------------------------------------------
def check():
    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        print("       Hint: did you add both nodes (TODO 3) and the START edge (TODO 4)?")
        return

    nodes = set(graph.get_graph().nodes) - {"__start__", "__end__"}
    if nodes == {"make_greeting", "shout"}:
        print("[PASS] Graph has nodes make_greeting and shout")
    else:
        print(f"[FAIL] Expected nodes make_greeting and shout, found: {sorted(nodes)}")
        return

    try:
        result = graph.invoke({"name": "toni"})
    except Exception as e:
        print(f"[FAIL] The graph crashed while running: {type(e).__name__}: {e}")
        return

    print(f"       Final state: {result}")
    ok = True
    if result.get("greeting") == "HELLO, TONI!":
        print("[PASS] greeting is 'HELLO, TONI!'")
    else:
        print(f"[FAIL] greeting should be 'HELLO, TONI!', got {result.get('greeting')!r}")
        print("       Hint: check make_greeting first (TODO 1), then shout (TODO 2)")
        ok = False
    if result.get("loud") is True:
        print("[PASS] loud is True")
    else:
        print(f"[FAIL] loud should be True, got {result.get('loud')!r}")
        ok = False

    if ok:
        print("\nModule 1 complete! You built and ran your first graph.")
        print("Bonus 1: add  print(graph.get_graph().draw_mermaid())  and paste the output into https://mermaid.live")


if __name__ == "__main__":
    check()
