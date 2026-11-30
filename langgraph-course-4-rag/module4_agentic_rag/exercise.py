"""
Module 4: Agentic RAG: search is a tool, Claude decides when and what to search
                 +--------------+
                 v              |
    START --> agent --------> tools      (tools runs search_docs)
                 |
                 +--> END

Self-check (free, fake Claude):    .venv/Scripts/python module4_agentic_rag/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python module4_agentic_rag/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module4_agentic_rag/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from course_helpers import call_claude, last_text
from rag_library import format_sources, load_chunks, search   # Modules 1-3, ready-made

client = None             # filled in at the bottom: a fake, pretend or real Claude
CHUNKS = load_chunks()
# -----------------------------------------------------------------------------

AGENT_SYSTEM = ("You are the coffee shop's assistant. Before answering a question about the shop, use the "
                "search_docs tool to look up the facts; you may search more than once, with different words. "
                "Answer only from what the searches return and cite source ids like [shipping-2]. For greetings "
                "and small talk, answer directly without searching. If the documents don't have the answer, "
                "say: I don't know based on the documents.")


# TODO 1: describe the search tool
#   name: "search_docs"
#   description: what's in the documents and how to search (see LESSON.md)
#   one required input: "query", a string
#   EXAMPLE
#     (not a function, a description) Once Claude has it, Claude asks for a search with a block like:
#         {"type": "tool_use", "id": "toolu_01", "name": "search_docs", "input": {"query": "express shipping price"}}
#     and your tools node runs  search_docs(**block["input"])  =  search_docs(query="express shipping price")
SEARCH_TOOL = {
    "name": "search_docs",
    "description": ("Search the coffee shop's documents (shipping, returns, products, store, loyalty). "
                    "Use short keyword queries, e.g. 'express shipping price'."),
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "A few keywords to search for"}},
        "required": ["query"],
    },
}


# TODO 2: search_docs(query) -> str
#   - results = search(query, CHUNKS, k=3)
#   - nothing found -> return "No matching documents."
#   - otherwise     -> return format_sources(results)   (the "[id] text" lines)
#   EXAMPLE
#     search_docs("express shipping price")
#     -> "[shipping-3] Express shipping takes 1 to 2 business days and costs $12.50. ...\n"
#        "[shipping-2] Standard shipping takes 3 to 5 business days and costs $4.90. ...\n"
#        "[returns-2] Opened bags can be returned within 14 days if you are not happy with the taste. ..."
#     search_docs("tea")   -> "No matching documents."
def search_docs(query):
    results = search(query, CHUNKS, k=3)
    if results :
        return format_sources(results)
    return "No matching documents."


class State(TypedDict):
    messages: Annotated[list, operator.add]


# TODO 3: agent: call Claude with ALL messages, system=AGENT_SYSTEM and tools=[SEARCH_TOOL]
#   and return ONE assistant message (same as Course 2)
#   EXAMPLE
#     input state:  {"messages": [{"role": "user", "content": "How much is express shipping?"}]}
#     returns:      {"messages": [{"role": "assistant", "content": [
#                       {"type": "text", "text": "Let me look that up."},
#                       {"type": "tool_use", "id": "toolu_01", "name": "search_docs",
#                        "input": {"query": "express shipping price"}}]}]}
#     (Claude's exact words vary; content is the list of blocks from response.content, as dicts)
def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=AGENT_SYSTEM, tools=[SEARCH_TOOL])
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}



# TODO 4: tools: for every "tool_use" block in the last message, run search_docs(**block["input"])
#   and return ONE user message with all the tool_result dicts (same as Course 2)
#   EXAMPLE
#     input state:  {"messages": [..., {"role": "assistant", "content": [
#                       {"type": "text", "text": "Let me look that up."},
#                       {"type": "tool_use", "id": "toolu_01", "name": "search_docs",
#                        "input": {"query": "express shipping price"}}]}]}
#     returns:      {"messages": [{"role": "user", "content": [
#                       {"type": "tool_result", "tool_use_id": "toolu_01",
#                        "content": "[shipping-3] Express shipping takes 1 to 2 business days...\n[shipping-2] ..."}]}]}
def tools(state: State) -> dict:
    results = []
    for block in state["messages"][-1]["content"]:
        if block["type"] == "tool_use":
            results.append({"type": "tool_result", "tool_use_id": block["id"],
                            "content": search_docs(**block["input"])})
    return {"messages": [{"role": "user", "content": results}]}



# TODO 5: route: "tools" if the last message has a "tool_use" block, otherwise END
#   EXAMPLE
#     last message {"role": "assistant", "content": [{"type": "tool_use", ...}]}         -> "tools"
#     last message {"role": "assistant", "content": [{"type": "text", "text": "It costs..."}]} -> END
def route(state: State) -> str:
    if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]):
        return "tools"
    return END


# TODO 6: build the graph: START -> agent, conditional edge from agent, tools -> agent,
#   compiled WITH a checkpointer (so follow-up questions work)
#   EXAMPLE
#     graph = build_graph()
#     ask(graph, "t1", "How much is express shipping?")   -> "Express shipping costs $12.50 [shipping-3]."
#     ask(graph, "t1", "And how long does it take?")      -> "It takes 1 to 2 business days [shipping-3]."
#     (the 2nd question only makes sense because the checkpointer remembers thread "t1")
def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


# Done for you: send one message in a thread, get Claude's final text
def ask(graph, thread: str, text: str) -> str:
    config = {"configurable": {"thread_id": thread}}
    return last_text(graph.invoke({"messages": [{"role": "user", "content": text}]}, config))


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path

    schema = SEARCH_TOOL.get("input_schema", {})
    if (SEARCH_TOOL.get("name") == "search_docs" and SEARCH_TOOL.get("description")
            and schema.get("properties", {}).get("query", {}).get("type") == "string"
            and schema.get("required") == ["query"]):
        print("[PASS] TODO 1: search_docs tool described")
    else:
        print(f"[FAIL] TODO 1: SEARCH_TOOL needs name 'search_docs', a description and a required string 'query'")
        print(f"       got {SEARCH_TOOL}")
        return

    try:
        hit, miss = search_docs("express shipping price"), search_docs("tea")
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    want_hit = format_sources(search("express shipping price", CHUNKS, k=3))
    if hit == want_hit and miss == "No matching documents.":
        print("[PASS] TODO 2: search_docs returns '[id] text' lines, or 'No matching documents.'")
    else:
        print(f"[FAIL] TODO 2: search_docs('express shipping price') should return:\n       {want_hit!r:.200}")
        print(f"       got {hit!r:.200}\n       and search_docs('tea') should be 'No matching documents.', got {miss!r}")
        return

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return
    if graph.checkpointer is None:
        print("[FAIL] TODO 6: compile WITH a checkpointer so follow-up questions work")
        return

    def run(thread, text, script):
        global client
        client = fake = FakeClaude(script)
        config = {"configurable": {"thread_id": thread}}
        path = node_path(graph, {"messages": [{"role": "user", "content": text}]}, config)
        return path, graph.get_state(config).values, fake

    ok = True
    try:
        path, state, fake = run("a", "Hi!", [fake_text("Hello! Ask me about our coffee.")])
    except Exception as e:
        print(f"[FAIL] 'Hi!' crashed: {type(e).__name__}: {e}")
        return
    request = fake.requests[0] if fake.requests else {}
    if path == ["agent"] and request.get("system") == AGENT_SYSTEM \
            and [t.get("name") for t in request.get("tools", [])] == ["search_docs"]:
        print("[PASS] 'Hi!' -> agent answers directly (the tool was offered, but not needed)")
    else:
        print(f"[FAIL] 'Hi!' should go agent -> END with system=AGENT_SYSTEM and tools=[SEARCH_TOOL]; path {path}")
        print("       Hint: TODO 3 and TODO 5")
        return

    try:
        path, state, fake = run("b", "When will my delivery arrive?", [
            fake_tool_calls(("toolu_1", "search_docs", {"query": "shipping time"})),
            fake_text("Standard shipping takes 3 to 5 business days [shipping-2]."),
        ])
    except Exception as e:
        print(f"[FAIL] A question with a search crashed: {type(e).__name__}: {e}")
        return
    sent = fake.requests[1]["messages"][-1]["content"] if len(fake.requests) > 1 else None
    want = [{"type": "tool_result", "tool_use_id": "toolu_1", "content": search_docs("shipping time")}]
    if path == ["agent", "tools", "agent"] and sent == want \
            and last_text(state) == "Standard shipping takes 3 to 5 business days [shipping-2].":
        print("[PASS] Claude rewrote 'delivery' as the query 'shipping time'; tools searched and sent the chunks back")
    else:
        print(f"[FAIL] expected agent -> tools -> agent with the search results sent back; path {path}")
        print(f"       sent back: {sent!r:.200}")
        print("       Hint: TODO 4 (tool_result with tool_use_id and content=search_docs(**block['input']))")
        ok = False

    try:
        path, state, fake = run("b", "And express?", [
            fake_tool_calls(("toolu_2", "search_docs", {"query": "express shipping"})),
            fake_text("Express takes 1 to 2 business days [shipping-3]."),
        ])
    except Exception as e:
        print(f"[FAIL] The follow-up crashed: {type(e).__name__}: {e}")
        return
    if len(fake.requests[0].get("messages", [])) == 5:
        print("[PASS] the follow-up 'And express?' was sent with the earlier conversation (memory works)")
    else:
        print(f"[FAIL] the follow-up should send 5 messages (the earlier 4 + the new one), "
              f"sent {len(fake.requests[0].get('messages', []))}")
        ok = False

    if ok:
        print("\nModule 4 complete! Chat with your agentic RAG assistant for free:")
        print("  .\\.venv\\Scripts\\python module4_agentic_rag\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendRagClaude, real_client
    if pretend:
        client = PretendRagClaude()
        print("Using the PRETEND Claude: free; it searches with your exact words and quotes the best chunk.")
    else:
        client = real_client()
    graph = build_graph()
    config = {"configurable": {"thread_id": "live-rag"}}
    print("Ask about the coffee shop. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        for step in graph.stream({"messages": [{"role": "user", "content": text}]}, config, stream_mode="updates"):
            for block in (step.get("agent") or {}).get("messages", [{}])[0].get("content", []):
                if block.get("type") == "tool_use":
                    print(f"   [search_docs({block['input'].get('query')!r})]")
        print(f"Claude: {last_text(graph.get_state(config).values)}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
