"""
Module 2: A chatbot with memory
Build:  START -> chatbot (asks Claude with the WHOLE conversation) -> END,  with a checkpointer

Self-check (free, fake Claude):  .venv/Scripts/python module2_chat_memory/exercise.py
Live (real Claude):              .venv/Scripts/python module2_chat_memory/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course_helpers.py
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from course_helpers import call_claude

client = None  # filled in at the bottom: a fake Claude (self-check) or the real one (live)
# -----------------------------------------------------------------------------

SYSTEM_PROMPT = "You are a friendly assistant. Keep answers short."


# TODO 1: The state has one field, `messages`: a list that GROWS (new messages get added).
#   Hint: Annotated[list, operator.add]
class State(TypedDict):
    messages: Annotated[list, operator.add]


# TODO 2: chatbot
#   - send ALL of state["messages"] to Claude, with SYSTEM_PROMPT
#   - return {"messages": [ <one assistant message> ]}
#     where the assistant message is:
#       {"role": "assistant", "content": [block.to_dict() for block in response.content]}
def chatbot(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM_PROMPT)
    return {"messages": [{"role": "assistant",
                          "content": [b.to_dict() for b in response.content]}]}


# TODO 3: build the graph START -> chatbot -> END and compile it WITH a checkpointer
def build_graph():
    builder = StateGraph(State)
    builder.add_node("chatbot", chatbot)
    builder.add_edge(START, "chatbot")
    builder.add_edge("chatbot", END)
    graph = builder.compile(checkpointer=InMemorySaver())
    return graph


# TODO 4: ask
#   Send ONE user message to the graph in the given thread and return Claude's answer as text.
#   1. config = {"configurable": {"thread_id": thread}}
#   2. result = graph.invoke({"messages": [ <one user message dict> ]}, config)
#   3. take the LAST message in result["messages"] and join the "text" of its text blocks
#   Hint: "".join(b["text"] for b in last["content"] if b["type"] == "text")
def ask(graph, thread: str, text: str) -> str:
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    response = result["messages"][-1].join(b["text"] for b in last["content"] if b["type"] == "text")
    return response

def ask(graph, thread: str, text: str) -> str:
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    last = result["messages"][-1]
    return "".join(b["text"] for b in last["content"] if b["type"] == "text")

# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text
    fake = FakeClaude([
        fake_text("Nice to meet you, Ana!"),
        fake_text("Your name is Ana."),
        fake_text("Hello! Who are you?"),
    ])
    client = fake

    try:
        graph = build_graph()
        if graph.checkpointer is None:
            print("[FAIL] TODO 3: compile the graph with a checkpointer, or it forgets every turn")
            return
        replies = [
            ask(graph, "ana", "My name is Ana."),
            ask(graph, "ana", "What's my name?"),
            ask(graph, "ben", "Hi there"),
        ]
    except Exception as e:
        print(f"[FAIL] Crashed: {type(e).__name__}: {e}")
        if "can only concatenate" in str(e):
            print("       Hint: return {'messages': [assistant_message]}, a LIST with one message")
        return

    expected = ["Nice to meet you, Ana!", "Your name is Ana.", "Hello! Who are you?"]
    if replies == expected:
        print("[PASS] ask() returns Claude's text for each turn")
    else:
        print(f"[FAIL] ask() should return {expected}\n       got {replies}")
        print("       Hint: check TODO 4 (read the LAST message's text blocks)")
        return

    sent = [r.get("messages", []) for r in fake.requests]
    roles = [[m["role"] for m in msgs] for msgs in sent]
    ok = True
    if roles[1] == ["user", "assistant", "user"]:
        print("[PASS] Turn 2 sent the whole conversation (user, assistant, user)")
    else:
        print(f"[FAIL] Turn 2 should send roles ['user', 'assistant', 'user'], sent {roles[1]}")
        print("       Hint: is TODO 1 using operator.add? Does chatbot send state['messages']?")
        ok = False
    if roles[2] == ["user"]:
        print("[PASS] Thread 'ben' started a fresh conversation")
    else:
        print(f"[FAIL] A new thread should start fresh with ['user'], sent {roles[2]}")
        ok = False
    saved = sent[1][1] if len(sent[1]) > 1 else {}
    if saved.get("content") == [{"type": "text", "text": "Nice to meet you, Ana!"}]:
        print("[PASS] Claude's reply was saved as a list of block dicts")
    else:
        print(f"[FAIL] The saved assistant message should be "
              f"{{'role': 'assistant', 'content': [{{'type': 'text', 'text': 'Nice to meet you, Ana!'}}]}}")
        print(f"       got {saved}")
        ok = False
    if all(r.get("system") == SYSTEM_PROMPT for r in fake.requests):
        print("[PASS] SYSTEM_PROMPT sent every time")
    else:
        print("[FAIL] Pass system=SYSTEM_PROMPT to call_claude")
        ok = False

    if ok:
        print("\nModule 2 self-check complete! Now chat with the real Claude:")
        print("  .\\.venv\\Scripts\\python module2_chat_memory\\exercise.py live")


def live():
    global client
    from course_helpers import real_client
    client = real_client()
    graph = build_graph()
    print("Chat with Claude. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        print(f"Claude: {ask(graph, 'live-chat', text)}\n")


if __name__ == "__main__":
    live() if "live" in sys.argv[1:] else check()
