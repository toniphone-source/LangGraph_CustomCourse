"""
Module 4: Memory (reducers + checkpointer)
Build a shopping list bot that remembers items between invokes.

    START --> handle --> END        (one node, but with memory!)

Fill in every TODO, then run this file.
"""
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver


# TODO 1: Make `items` ADD new items to the list instead of replacing it.
#   Hint: Annotated[list[str], operator.add]
class State(TypedDict):
    command: str       # what the user typed, e.g. "add milk" or "show"
    items: Annotated[list[str], operator.add]   # <- change this line
    reply: str         # the bot's answer


# TODO 2: The handle node.
#   - "add <item>"  -> return {"items": [item], "reply": "Added <item>"}
#                      (return ONLY the new item, in a list. The reducer does the adding.)
#   - "show"        -> if the list has items: {"reply": "Your list: milk, eggs"}
#                      if it's empty:          {"reply": "Your list is empty"}
#   - anything else -> {"reply": "Sorry, I only understand 'add <item>' and 'show'"}
#
#   Hints:
#     command.startswith("add ")     -> True for "add milk"
#     command[4:]                    -> "milk"  (everything after the first 4 characters)
#     ", ".join(["milk", "eggs"])    -> "milk, eggs"
#     state.get("items", [])         -> the list, or [] if there is none yet
def handle(state: State) -> dict:
    command = state["command"]
    item = command[4:]
    if command.startswith("add "):
        return {"items": [item], "reply": f"Added {item}"}
    if command == "show" and state.get("items", [])==[] :
            return  {"reply": "Your list is empty"}
    if command == "show" and not(state.get("items", [])==[]):
            list  = state["items"]
            list2 = ", ".join(list)
            return  {"reply": f"Your list: {list2}"}
    return {"reply": "Sorry, I only understand 'add <item>' and 'show'"}
    
def build_graph():
    builder = StateGraph(State)
    builder.add_node("handle", handle)
    builder.add_edge(START, "handle")
    builder.add_edge("handle", END)
    graph = builder.compile(checkpointer=InMemorySaver())
    print("===== Copy everything below this line into https://mermaid.live =====")
    print(graph.get_graph().draw_mermaid())
    print("===== Copy everything above this line =====")
    return graph
    # TODO 3: Compile WITH a checkpointer so the graph remembers between invokes.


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
