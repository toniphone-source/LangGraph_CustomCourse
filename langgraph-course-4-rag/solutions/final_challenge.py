"""
SOLUTION: Final challenge, chat with your own documents
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import operator
import re
from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from course_helpers import call_claude, last_text
from rag_library import NO_ANSWER, format_sources, load_chunks, search

client = None                                          # a fake, pretend or real Claude (set at the bottom)
MY_DOCS = pathlib.Path(__file__).resolve().parents[1] / "final_challenge" / "my_docs"
CHUNKS = load_chunks(MY_DOCS)                          # your notes, cut into chunks
CHUNK_IDS = {c["id"] for c in CHUNKS}                  # every id that really exists, e.g. {"plants-1", ...}
# -----------------------------------------------------------------------------

AGENT_SYSTEM = ("You are a helpful assistant for the user's personal notes. Before answering a question about "
                "them, use the search_docs tool; you may search more than once, with different words. Answer only "
                "from what the searches return and cite source ids like [plants-1]. For greetings and small talk, "
                "answer directly. If the notes don't have the answer, say: I don't know based on the documents.")

SEARCH_TOOL = {
    "name": "search_docs",
    "description": ("Search the user's personal notes (for example plant care and bike maintenance). "
                    "Use short keyword queries, e.g. 'fern water'."),
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "A few keywords to search for"}},
        "required": ["query"],
    },
}


def search_docs(query):
    results = search(query, CHUNKS, k=3)
    if not results:
        return "No matching documents."
    return format_sources(results)


class State(TypedDict):
    messages: Annotated[list, operator.add]
    warning: str


def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=AGENT_SYSTEM, tools=[SEARCH_TOOL])
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


def tools(state: State) -> dict:
    results = []
    for block in state["messages"][-1]["content"]:
        if block["type"] == "tool_use":
            results.append({"type": "tool_result", "tool_use_id": block["id"],
                            "content": search_docs(**block["input"])})
    return {"messages": [{"role": "user", "content": results}]}


def route(state: State) -> Literal["tools", "check_citations"]:
    if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]):
        return "tools"
    return "check_citations"


def check_citations(state: State) -> dict:
    answer = last_text(state)
    cited = re.findall(r"\[([\w.-]+)\]", answer)
    unknown = [i for i in cited if i not in CHUNK_IDS]
    if unknown:
        return {"warning": "Unknown sources: " + ", ".join(unknown)}
    return {"warning": ""}


def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_node("check_citations", check_citations)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    builder.add_edge("check_citations", END)
    return builder.compile(checkpointer=InMemorySaver())


def ask(graph, thread: str, text: str):
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    return last_text(result), result.get("warning", "")


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path

    if not CHUNKS:
        print(f"[FAIL] my_docs has no .md or .txt files: put some notes in {MY_DOCS}")
        return
    samples = {p.name for p in MY_DOCS.iterdir()} >= {"plants.md", "bike.md"}
    schema = SEARCH_TOOL.get("input_schema", {})
    if not (SEARCH_TOOL.get("name") == "search_docs" and SEARCH_TOOL.get("description")
            and schema.get("properties", {}).get("query", {}).get("type") == "string"
            and schema.get("required") == ["query"]):
        print(f"[FAIL] TODO 1: SEARCH_TOOL needs name 'search_docs', a description and a required string 'query'")
        return
    print("[PASS] TODO 1: search tool described")
    try:
        if search_docs("zzzz nothing matches") != "No matching documents." or \
                search_docs("water fern" if samples else CHUNKS[0]["text"]) != format_sources(
                    search("water fern" if samples else CHUNKS[0]["text"], CHUNKS, k=3)):
            print("[FAIL] TODO 2: search_docs should return format_sources(search(query, CHUNKS, k=3)),"
                  " or 'No matching documents.'")
            return
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    print("[PASS] TODO 2: search_docs searches your notes")

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return
    if graph.checkpointer is None:
        print("[FAIL] TODO 7: compile WITH a checkpointer")
        return

    real_id = sorted(CHUNK_IDS)[0]
    tests = [
        ("Hi!", [fake_text("Hello! Ask me about your notes.")], ["agent", "check_citations"], ""),
        ("A question", [fake_tool_calls(("toolu_1", "search_docs", {"query": "water fern"})),
                        fake_text(f"Here is the answer [{real_id}].")],
         ["agent", "tools", "agent", "check_citations"], ""),
        ("Another question", [fake_text("Water it daily [made-up-9] [ghost-2].")],
         ["agent", "check_citations"], "Unknown sources: made-up-9, ghost-2"),
    ]
    for n, (text, script, want_path, want_warning) in enumerate(tests):
        client = FakeClaude(script)
        config = {"configurable": {"thread_id": f"t{n}"}}
        try:
            path = node_path(graph, {"messages": [{"role": "user", "content": text}]}, config)
            warning = graph.get_state(config).values.get("warning")
        except Exception as e:
            print(f"[FAIL] {text!r} crashed: {type(e).__name__}: {e}")
            return
        if path != want_path:
            print(f"[FAIL] {text!r}: expected path {' -> '.join(want_path)}, got {' -> '.join(path)}")
            print("       Hint: TODO 5 (route to check_citations, not END) and TODO 7 (check_citations -> END)")
            return
        if warning != want_warning:
            print(f"[FAIL] {text!r}: expected warning {want_warning!r}, got {warning!r}")
            print("       Hint: TODO 6: unknown = cited ids NOT in CHUNK_IDS, joined with ', '")
            return
        print(f"[PASS] {' -> '.join(path)}   warning={warning!r}")

    print("\nAll tests pass! Chat with your notes for free:")
    print("  .\\.venv\\Scripts\\python final_challenge\\exercise.py fake")
    if samples:
        print("Then put your OWN .md/.txt files in final_challenge/my_docs and chat again.")


def live(pretend=False):
    global client
    from course_helpers import PretendRagClaude, real_client
    if pretend:
        client = PretendRagClaude()
        print("Using the PRETEND Claude: free; it searches with your exact words and quotes the best chunk.")
    else:
        client = real_client()
    graph = build_graph()
    print(f"Chatting with {len(CHUNKS)} chunks from: {', '.join(sorted({c['source'] for c in CHUNKS}))}")
    print("Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        answer, warning = ask(graph, "live-notes", text)
        print(f"Claude: {answer}")
        if warning:
            print(f"   [!] {warning}")
        print()


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
