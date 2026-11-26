"""
SOLUTION: Module 4, memory (reducers + checkpointer)
"""
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver


class State(TypedDict):
    command: str
    items: Annotated[list[str], operator.add]
    reply: str


def handle(state: State) -> dict:
    command = state["command"].strip()

    if command.startswith("add "):
        item = command[4:]
        return {"items": [item], "reply": f"Added {item}"}

    if command == "show":
        items = state.get("items", [])
        if items:
            return {"reply": "Your list: " + ", ".join(items)}
        return {"reply": "Your list is empty"}

    return {"reply": "Sorry, I only understand 'add <item>' and 'show'"}


def build_graph():
    builder = StateGraph(State)
    builder.add_node("handle", handle)
    builder.add_edge(START, "handle")
    builder.add_edge("handle", END)

    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Self-check: don't edit below this line. Run the file to test your work.
# ---------------------------------------------------------------------------
TESTS = [
    # thread,   command,      expected reply
    ("kitchen", "show",       "Your list is empty"),
    ("kitchen", "add milk",   "Added milk"),
    ("kitchen", "add eggs",   "Added eggs"),
    ("kitchen", "show",       "Your list: milk, eggs"),
    ("office",  "show",       "Your list is empty"),          # different thread = separate list
    ("office",  "add coffee", "Added coffee"),
    ("kitchen", "add bread",  "Added bread"),
    ("kitchen", "show",       "Your list: milk, eggs, bread"),
    ("office",  "show",       "Your list: coffee"),
    ("office",  "dance",      "Sorry, I only understand 'add <item>' and 'show'"),
]


def check():
    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return

    if graph.checkpointer is None:
        print("[FAIL] TODO 3: the graph has no checkpointer, so it can't remember anything.")
        print("       Hint: builder.compile(checkpointer=InMemorySaver())")
        return

    all_ok = True
    for thread, command, expected in TESTS:
        config = {"configurable": {"thread_id": thread}}
        try:
            reply = graph.invoke({"command": command}, config).get("reply")
        except Exception as e:
            print(f"[FAIL] [{thread}] {command!r} crashed: {type(e).__name__}: {e}")
            if "can only concatenate" in str(e):
                print("       Hint: return the item inside a list: {'items': [item]}")
            all_ok = False
            break
        if reply == expected:
            print(f"[PASS] [{thread:7}] {command!r:13} -> {reply!r}")
        else:
            print(f"[FAIL] [{thread}] {command!r}")
            print(f"       expected: {expected!r}")
            print(f"       got:      {reply!r}")
            if "Your list:" in expected:
                print("       Hint: is TODO 1 done? Without the reducer, each add REPLACES the list.")
            all_ok = False
            break

    if all_ok:
        print("\nModule 4 complete! Your graph has memory.")
        print("Bonus 4: add a 'count' command.")


if __name__ == "__main__":
    check()
