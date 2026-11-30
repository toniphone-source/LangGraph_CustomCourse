"""
Module 3: The RAG graph
                              chunks found  --> generate  --+
    START --> retrieve -----+                                +--> END
                              nothing found --> no_answer --+

Self-check (free, fake Claude):    .venv/Scripts/python module3_rag_graph/exercise.py
Ask questions (free, pretend):     .venv/Scripts/python module3_rag_graph/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module3_rag_graph/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
from typing import Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from course_helpers import call_claude, text_of
from rag_library import NO_ANSWER, RAG_SYSTEM, load_chunks, search   # Modules 1-2, ready-made

client = None             # filled in at the bottom: a fake, pretend or real Claude
CHUNKS = load_chunks()    # all chunks of the docs/ folder, loaded once
# -----------------------------------------------------------------------------


class State(TypedDict):
    question: str     # input
    chunks: list      # set by retrieve
    answer: str       # set by generate or no_answer


# TODO 1: retrieve
#   Search CHUNKS for the question (k=3) and return {"chunks": <the results>}
#   EXAMPLE
#     input state:  {"question": "How long does standard shipping take?"}
#     returns:      {"chunks": [{"id": "shipping-2", "source": "shipping.md", "text": "Standard shipping...", "score": 0.485},
#                               {"id": "shipping-3", "source": "shipping.md", "text": "Express shipping...", "score": 0.298}]}
def retrieve(state: State) -> dict:
    chunks=load_chunks()
    searched = search(state["question"],chunks,3)
    return {"chunks": searched}



# TODO 2: build_prompt(question, chunks) -> str
#   Exactly this shape (see LESSON.md):
#     "Sources:\n" + one line per chunk "[<id>] <text>" joined with "\n" + "\n\nQuestion: " + question
#   HINT: "\n".join(f"[{c['id']}] {c['text']}" for c in chunks)
#   EXAMPLE
#     build_prompt("How much is shipping?", [{"id": "shipping-2", "text": "Standard shipping costs $4.90."}])
#     -> "Sources:\n[shipping-2] Standard shipping costs $4.90.\n\nQuestion: How much is shipping?"
#     which prints as:
#         Sources:
#         [shipping-2] Standard shipping costs $4.90.
#
#         Question: How much is shipping?
def build_prompt(question, chunks):
    sources = "\n".join(f"[{c['id']}] {c['text']}" for c in chunks)
    return f"Sources:\n{sources}\n\nQuestion: {question}"


# TODO 3: generate
#   Ask Claude with ONE user message whose content is build_prompt(...), and system=RAG_SYSTEM.
#   Return {"answer": <Claude's text>}
#   EXAMPLE
#     input state:  {"question": "How long does standard shipping take?",
#                    "chunks": [{"id": "shipping-2", "text": "Standard shipping takes 3 to 5 business days...", ...}]}
#     returns:      {"answer": "Standard shipping takes 3 to 5 business days [shipping-2]."}
#     (Claude's exact words vary)
def generate(state: State) -> dict:
    response = call_claude(client, [{"role": "user", "content": build_prompt(state["question"], state["chunks"])}], system=RAG_SYSTEM)
    return {"answer": text_of(response)}

# TODO 4: no_answer: no Claude call at all, just  {"answer": NO_ANSWER}
#   EXAMPLE
#     input state:  {"question": "Do you sell tea?", "chunks": []}
#     returns:      {"answer": "I don't know based on the documents."}         (that's NO_ANSWER)
def no_answer(state: State) -> dict:
    return {"answer": NO_ANSWER}


# TODO 5: route_after_retrieve: "generate" if any chunks were found, otherwise "no_answer"
#   EXAMPLE
#     {"question": "...", "chunks": [{"id": "shipping-2", ...}]}   -> "generate"
#     {"question": "Do you sell tea?", "chunks": []}            -> "no_answer"
def route_after_retrieve(state: State) -> Literal["generate", "no_answer"]:
    if state["chunks"] == [] :
        return "no_answer"
    return "generate"



# TODO 6: build the graph
#   START -> retrieve,  conditional edge from retrieve using route_after_retrieve,
#   generate -> END,  no_answer -> END
#   EXAMPLE
#     graph = build_graph()
#     graph.invoke({"question": "Do you sell tea?"})
#     -> {"question": "Do you sell tea?", "chunks": [], "answer": "I don't know based on the documents."}
#     graph.invoke({"question": "How long does standard shipping take?"})
#     -> {"question": "...", "chunks": [<shipping-2>, <shipping-3>],
#         "answer": "Standard shipping takes 3 to 5 business days [shipping-2]."}
def build_graph():
    builder = StateGraph(State)
    builder.add_node("no_answer", no_answer)
    builder.add_node("generate", generate)
    builder.add_node("retrieve", retrieve)
    builder.add_edge(START, "retrieve")
    builder.add_conditional_edges("retrieve", route_after_retrieve)
    builder.add_edge("no_answer", END)
    builder.add_edge("generate", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    import rag_library
    from course_helpers import FakeClaude, fake_text, node_path

    question = "How long does standard shipping take?"
    expected_prompt = rag_library.build_prompt(question, search(question, CHUNKS))

    try:
        prompt = build_prompt(question, search(question, CHUNKS))
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    if prompt == expected_prompt:
        print("[PASS] TODO 2: build_prompt makes exactly the right message")
    else:
        print("[FAIL] TODO 2: build_prompt should return:")
        print("       " + repr(expected_prompt))
        print("       got:")
        print("       " + repr(prompt))
        return

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return

    ok = True
    reply = "Standard shipping takes 3 to 5 business days [shipping-2]."
    client = fake = FakeClaude([fake_text(reply)])
    try:
        path = node_path(graph, {"question": question})
        client = fake = FakeClaude([fake_text(reply)])
        result = graph.invoke({"question": question})
    except Exception as e:
        print(f"[FAIL] The graph crashed on a shipping question: {type(e).__name__}: {e}")
        return
    if path == ["retrieve", "generate"] and [c.get("id") for c in result.get("chunks", [])] == ["shipping-2", "shipping-3"]:
        print("[PASS] retrieve found shipping-2 and shipping-3, then went to generate")
    else:
        print(f"[FAIL] expected path retrieve -> generate with chunks shipping-2, shipping-3")
        print(f"       got path {path}, chunks {[c.get('id') for c in result.get('chunks', []) or []]}")
        return
    request = fake.requests[0] if fake.requests else {}
    if request.get("messages") == [{"role": "user", "content": expected_prompt}] and request.get("system") == RAG_SYSTEM:
        print("[PASS] generate sent ONE user message with the sources + question, and RAG_SYSTEM")
    else:
        print(f"[FAIL] generate should send [{{'role': 'user', 'content': build_prompt(...)}}] with system=RAG_SYSTEM")
        print(f"       sent messages={request.get('messages')!r:.120} system={request.get('system')!r:.60}")
        ok = False
    if result.get("answer") == reply:
        print(f"[PASS] answer: {reply}")
    else:
        print(f"[FAIL] answer should be Claude's text, got {result.get('answer')!r}")
        ok = False

    client = fake = FakeClaude([])   # Claude must NOT be called for this one
    try:
        path = node_path(graph, {"question": "Do you sell tea?"})
        result = graph.invoke({"question": "Do you sell tea?"})
    except Exception as e:
        print(f"[FAIL] 'Do you sell tea?' crashed: {type(e).__name__}: {e}")
        if "more times than expected" in str(e):
            print("       Claude was called, but nothing was found: route to no_answer instead (TODO 5)")
        return
    if path == ["retrieve", "no_answer"] and result.get("answer") == NO_ANSWER and not fake.requests:
        print("[PASS] 'Do you sell tea?' -> nothing found -> no_answer, without calling Claude")
    else:
        print(f"[FAIL] 'Do you sell tea?' should go retrieve -> no_answer and answer {NO_ANSWER!r}")
        print(f"       got path {path}, answer {result.get('answer')!r}")
        ok = False

    if ok:
        print("\nModule 3 complete! Ask the coffee shop questions for free:")
        print("  .\\.venv\\Scripts\\python module3_rag_graph\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendRagClaude, real_client
    if pretend:
        client = PretendRagClaude()
        print("Using the PRETEND Claude: free, it quotes the best-matching chunk from the sources.")
    else:
        client = real_client()
    graph = build_graph()
    print("Ask about the coffee shop (shipping, returns, products, store, loyalty). Type 'quit' to exit.\n")
    while True:
        question = input("Question: ")
        if question.strip().lower() == "quit":
            break
        result = graph.invoke({"question": question})
        print(f"   [sources: {', '.join(c['id'] for c in result['chunks']) or 'none'}]")
        print(f"Answer: {result['answer']}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
