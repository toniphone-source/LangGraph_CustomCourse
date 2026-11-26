"""
SOLUTION: Final challenge, to-do assistant chatbot

Run the automatic test:   .venv/Scripts/python solutions/final_challenge.py test
Chat with your bot:       .venv/Scripts/python solutions/final_challenge.py
"""
import operator
import sys
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver


class State(TypedDict):
    text: str
    intent: str
    todos: Annotated[list[str], operator.add]
    reply: str


def classify(state: State) -> dict:
    text = state["text"].strip().lower()
    if text in ("hi", "hello"):
        return {"intent": "greet"}
    if text.startswith("todo "):
        return {"intent": "add_todo"}
    if text == "list":
        return {"intent": "list"}
    return {"intent": "help"}


def greet(state: State) -> dict:
    return {"reply": "Hi! I'm your to-do assistant. Type 'help' to see what I can do."}


def add_todo(state: State) -> dict:
    task = state["text"].strip()[5:]          # everything after "todo "
    return {"todos": [task], "reply": f"Saved: {task}"}


def list_todos(state: State) -> dict:
    todos = state.get("todos", [])
    if not todos:
        return {"reply": "You have no to-dos yet."}
    lines = ["Your to-dos:"]
    for i, todo in enumerate(todos, start=1):
        lines.append(f"  {i}. {todo}")
    return {"reply": "\n".join(lines)}


def help_node(state: State) -> dict:
    return {"reply": "Commands: hi, todo <task>, list, quit"}


def route(state: State) -> str:
    # Intent names match node names here, so we can return the intent directly.
    return state["intent"]


def build_graph():
    builder = StateGraph(State)

    builder.add_node("classify", classify)
    builder.add_node("greet", greet)
    builder.add_node("add_todo", add_todo)
    builder.add_node("list", list_todos)      # node name "list", function list_todos
    builder.add_node("help", help_node)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", route)
    for name in ("greet", "add_todo", "list", "help"):
        builder.add_edge(name, END)

    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# The chat loop: already written for you. Read it, it's plain Python!
# ---------------------------------------------------------------------------
def chat():
    graph = build_graph()
    config = {"configurable": {"thread_id": "my-chat"}}
    print("To-do assistant. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            print("Bot: Bye!")
            break
        result = graph.invoke({"text": text}, config)
        print(f"Bot: {result['reply']}")


# ---------------------------------------------------------------------------
# Automatic test: don't edit below this line.
# ---------------------------------------------------------------------------
TESTS = [
    ("list", "You have no to-dos yet."),
    ("Hello", "Hi! I'm your to-do assistant. Type 'help' to see what I can do."),
    ("todo buy coffee", "Saved: buy coffee"),
    ("todo call mom", "Saved: call mom"),
    ("list", "Your to-dos:\n  1. buy coffee\n  2. call mom"),
    ("what can you do?", "Commands: hi, todo <task>, list, quit"),
]


def test():
    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return
    if graph.checkpointer is None:
        print("[FAIL] No checkpointer: the bot will forget everything between messages.")
        return
    config = {"configurable": {"thread_id": "test"}}
    for text, expected in TESTS:
        try:
            reply = graph.invoke({"text": text}, config).get("reply")
        except Exception as e:
            print(f"[FAIL] {text!r} crashed: {type(e).__name__}: {e}")
            return
        if reply == expected:
            print(f"[PASS] {text!r}")
        else:
            print(f"[FAIL] {text!r}\n       expected: {expected!r}\n       got:      {reply!r}")
            return
    print("\nAll tests pass! Now chat with it:  .\\.venv\\Scripts\\python final_challenge\\exercise.py")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test()
    else:
        chat()
