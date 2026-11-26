"""
Final challenge: to-do assistant chatbot

                         +--> greet    --+
                         +--> add_todo --+
    START --> classify --+--> list     --+--> END
                         +--> help     --+

Run the automatic test:   .venv/Scripts/python final_challenge/exercise.py test
Chat with your bot:       .venv/Scripts/python final_challenge/exercise.py
"""
import operator
import sys
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver


# TODO 1: Define the State. You need:
#   - text:   what the user typed
#   - intent: "greet", "add_todo", "list" or "help"  (set by classify)
#   - todos:  a list of strings that GROWS (use a reducer!)
#   - reply:  the bot's answer
class State(TypedDict):
    text: str       # what the user typed, e.g. "add milk" or "show"
    intent : str
    todos: Annotated[list[str], operator.add]   # <- change this line
    reply: str         # the bot's answer
    


# TODO 2: classify node. Look at state["text"] and return {"intent": ...}
#   "hi" or "hello"      -> "greet"
#   starts with "todo "  -> "add_todo"
#   "list"               -> "list"
#   anything else        -> "help"
#   Tip: clean the text first with .strip().lower()
def classify(state: State) -> dict:
    text = state["text"].strip().lower()
    if text.startswith("hi") or text.startswith("hello"):
        return {"intent": "greet"}
    if text.startswith("todo"):
        return {"intent": "add_todo"}
    if text.startswith("list"):
        return {"intent": "list"}
    return {"intent": "help"}


# TODO 3: one node per intent. Each returns at least {"reply": ...}
#   See the rules table in LESSON.md for the exact replies.
#   For the numbered list, build the text with a loop, e.g.:
#       lines = ["Your to-dos:"]
#       for i, todo in enumerate(todos, start=1):   # enumerate gives you 1, 2, 3...
#           lines.append(f"  {i}. {todo}")
#       reply = "\n".join(lines)                    # "\n" = new line
def greet(state: State) -> dict:
    return {"reply": "Hi! I'm your to-do assistant. Type 'help' to see what I can do."}
    

def add_todo(state: State) -> dict:
    text = state["text"]
    item = text[5:]
    return {"todos": [item], "reply": f"Saved: {item}"}


def list_todos(state: State) -> dict:
    todos =state.get("todos", [])
    if todos !=[]:
        lines = ["Your to-dos:"]
        for i, todo in enumerate(todos, start=1):   # enumerate gives you 1, 2, 3...
           lines.append(f"  {i}. {todo}")
        reply = "\n".join(lines)
        return {"reply": reply}                 # "\n" = new line
    return {"reply": "You have no to-dos yet."}
        

def help_node(state: State) -> dict:
    return {"reply":"Commands: hi, todo <task>, list, quit"}


# TODO 4: the router. Return the node name for state["intent"].
#   Careful: your node names don't have to match the intent names exactly!
def route(state: State) -> str:
    return state["intent"] 


# TODO 5: build and compile the graph WITH a checkpointer.
#   Name the nodes: "classify", "greet", "add_todo", "list", "help"
def build_graph():
    builder = StateGraph(State)
    builder.add_node("classify", classify)
    builder.add_node("greet", greet)
    builder.add_node("add_todo", add_todo)
    builder.add_node("list", list_todos)
    builder.add_node("help", help_node)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", route)
    builder.add_edge("greet", END)
    builder.add_edge("add_todo", END)
    builder.add_edge("list", END)
    builder.add_edge("help", END)

    graph = builder.compile(checkpointer=InMemorySaver())
    
    return graph


#print("===== Copy everything below this line into https://mermaid.live =====")
 #   print(graph.get_graph().draw_mermaid())
  #  print("===== Copy everything above this line =====")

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
