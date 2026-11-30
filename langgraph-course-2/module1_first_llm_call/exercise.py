"""
Module 1: Claude inside a node
Build:  START -> explain (asks Claude) -> count_words (plain Python) -> END

Self-check (free, fake Claude):  .venv/Scripts/python module1_first_llm_call/exercise.py
Live (real Claude):              .venv/Scripts/python module1_first_llm_call/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course_helpers.py
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from course_helpers import call_claude, text_of

client = None  # filled in at the bottom: a fake Claude (self-check) or the real one (live)
# -----------------------------------------------------------------------------


class State(TypedDict):
    topic: str          # input, e.g. "volcanoes"
    explanation: str    # set by explain
    word_count: int     # set by count_words


SYSTEM_PROMPT = "Explain the topic like I'm 5 years old, in at most 3 short sentences."


# TODO 1: explain
#   Ask Claude about state["topic"] and return {"explanation": <Claude's text>}.
#   - messages: a list with ONE user message whose content is the topic
#   - pass SYSTEM_PROMPT as the system prompt
#   Hint: response = call_claude(client, [...], system=SYSTEM_PROMPT)
#   Hint: text_of(response) gives you the text
def explain(state: State) -> dict:   
    response = call_claude(
        client,
        [{"role": "user", "content": state["topic"]}],
        system=SYSTEM_PROMPT,
        )
    return {"explanation": text_of(response)}


# TODO 2: count_words (plain Python, like Course 1)
#   Return {"word_count": <number of words in the explanation>}
#   Hint: len("a b c".split()) is 3
def count_words(state: State) -> dict:
    Text = state["explanation"]
    return {"word_count": len(Text.split())}


# TODO 3: build the graph:  START -> explain -> count_words -> END
def build_graph():
    builder = StateGraph(State)
    builder.add_node("explain", explain)
    builder.add_node("count_words", count_words)
    builder.add_edge(START, "explain")
    builder.add_edge("explain", "count_words")
    builder.add_edge("count_words", END)
    graph = builder.compile()    
    return graph



# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text
    fake = FakeClaude([fake_text("A volcano is a mountain that burps hot melted rock.")])
    client = fake

    try:
        graph = build_graph()
        result = graph.invoke({"topic": "volcanoes"})
    except Exception as e:
        print(f"[FAIL] The graph crashed: {type(e).__name__}: {e}")
        return

    ok = True
    if len(fake.requests) == 1:
        print("[PASS] Claude was called once")
    else:
        print(f"[FAIL] Claude should be called exactly once, it was called {len(fake.requests)} times")
        print("       Hint: TODO 1 must call call_claude(...), and TODO 3 must connect the nodes")
        return

    request = fake.requests[0]
    msgs = request.get("messages", [])
    if msgs == [{"role": "user", "content": "volcanoes"}]:
        print("[PASS] Sent one user message with the topic")
    else:
        print(f"[FAIL] messages should be [{{'role': 'user', 'content': 'volcanoes'}}], got {msgs}")
        ok = False
    if request.get("system") == SYSTEM_PROMPT:
        print("[PASS] Used SYSTEM_PROMPT as the system prompt")
    else:
        print(f"[FAIL] system prompt should be SYSTEM_PROMPT, got {request.get('system')!r}")
        ok = False
    if result.get("explanation") == "A volcano is a mountain that burps hot melted rock.":
        print("[PASS] explanation holds Claude's text")
    else:
        print(f"[FAIL] explanation should be Claude's text, got {result.get('explanation')!r}")
        print("       Hint: return {'explanation': text_of(response)}")
        ok = False
    if result.get("word_count") == 10:
        print("[PASS] word_count is 10")
    else:
        print(f"[FAIL] word_count should be 10, got {result.get('word_count')!r}")
        ok = False

    if ok:
        print("\nModule 1 self-check complete! Now try it with the real Claude:")
        print("  .\\.venv\\Scripts\\python module1_first_llm_call\\exercise.py live")


def live():
    global client
    from course_helpers import real_client
    client = real_client()
    graph = build_graph()
    topic = input("What should Claude explain like you're 5? ")
    result = graph.invoke({"topic": topic})
    print(f"\n{result['explanation']}\n\n({result['word_count']} words)")


if __name__ == "__main__":
    live() if "live" in sys.argv[1:] else check()
