"""
Module 4: Managing the context window
    START --> compact --> agent <--> tools
                 |          |
                 |          +--> END
                 +-- the history is over TOKEN_LIMIT and the last turn is finished?
                     -> ask Claude for a summary, and REPLACE the whole history with:
                        [ one user message: "Summary of the conversation so far: ..." + the new question ]

Self-check (free, fake Claude):    .venv/Scripts/python module4_context/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python module4_context/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module4_context/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import json
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Overwrite
from course_helpers import call_claude, last_text, text_of
from harness_library import SUMMARY_PROMPT, run_tool, tool_specs, wants_tools   # Modules 2 + 4, ready-made

client = None                       # filled in at the bottom: a fake, pretend or real Claude
TOKEN_LIMIT = 500                   # tiny on purpose, so you see compaction happen after a few questions
SYSTEM = "You are the file assistant of Cerro Verde Coffee. Use the tools to answer. Keep answers short."
READ_ONLY = ["list_files", "read_file", "count_words", "search_files"]
# -----------------------------------------------------------------------------


# TODO 1: estimate_tokens(messages) -> a rough token count: 1 token is about 4 characters of text.
#   len(json.dumps(messages, default=str)) // 4      (default=str: some values aren't plain JSON)
#   EXAMPLE
#     estimate_tokens([{"role": "user", "content": "hi"}])  -> 8      (the JSON text is 33 characters)
def estimate_tokens(messages):
    return len(json.dumps(messages, default=str)) // 4


# TODO 2: tool_result_share(messages) -> how much of the context is tool results: a number from 0 to 1.
#   tool tokens = estimate_tokens() of all the "tool_result" blocks (from list-content messages), put in one list
#   share = tool tokens / estimate_tokens(messages)    (0.0 if there are no messages)
#   EXAMPLE
#     after reading two big files the share is often 0.8 or more: tool results fill the context, not the chat
def tool_result_share(messages):
    if not messages:
        return 0.0
    blocks = [b for m in messages if isinstance(m["content"], list) for b in m["content"] if b.get("type") == "tool_result"]
    return estimate_tokens(blocks) / estimate_tokens(messages)

# TODO 3: turn_finished(messages) -> True when it's safe to compact: there are messages, the last one is
#   an "assistant" message, and it asks for no tools (wants_tools(message) is False).
#   Never compact in the middle of a tool round: a tool_use must stay next to its tool_result.
#   EXAMPLE
#     [..., {"role": "assistant", "content": [{"type": "text", "text": "Done."}]}]      -> True
#     [..., {"role": "assistant", "content": [{"type": "tool_use", ...}]}]             -> False
#     [..., {"role": "user", "content": [{"type": "tool_result", ...}]}]               -> False
def turn_finished(messages):
    return bool(messages) and messages[-1]["role"] == "assistant" and not wants_tools(messages[-1])


class State(TypedDict):
    messages: Annotated[list, operator.add]
    compactions: Annotated[int, operator.add]     # how many times we compacted


# TODO 4: compact: runs at the start of every question. The new question is the LAST message.
#   question = state["messages"][-1];  history = everything before it
#   - estimate_tokens(history) <= TOKEN_LIMIT, or not turn_finished(history)  -> return {} (nothing to do)
#   - otherwise: summary = text_of(call_claude(client, history + [{"role": "user", "content": SUMMARY_PROMPT}]))
#     and REPLACE the whole history (operator.add would only append!) with ONE user message:
#       return {"messages": Overwrite([{"role": "user", "content":
#                   f"Summary of the conversation so far:\n{summary}\n\n{question['content']}"}]),
#               "compactions": 1}
#   EXAMPLE
#     before: 9 messages, about 1800 tokens, the last one "What did we talk about?"
#     after:  [{"role": "user", "content": "Summary of the conversation so far:\nThe user read menu.md ...\n\nWhat did we talk about?"}]
def compact(state: State) -> dict:
    question = state["messages"][-1]
    history =  state["messages"][:-1]
    if estimate_tokens(history)<= TOKEN_LIMIT or not turn_finished(history):
        return {}
    summary = text_of(call_claude(client, history + [{"role": "user", "content": SUMMARY_PROMPT}]))
    return {"messages": Overwrite([{"role": "user", "content":
    f"Summary of the conversation so far:\n{summary}\n\n{question['content']}"}]),
    "compactions": 1}

def agent(state: State) -> dict:
    """Done for you."""
    specs = [s for s in tool_specs() if s["name"] in READ_ONLY]
    response = call_claude(client, state["messages"], system=SYSTEM, tools=specs)
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


def tools(state: State) -> dict:
    """Done for you (Module 2)."""
    results = []
    for block in state["messages"][-1]["content"]:
        if block["type"] == "tool_use":
            content, is_error = run_tool(block["name"], block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": content,
                            **({"is_error": True} if is_error else {})})
    return {"messages": [{"role": "user", "content": results}]}


def route(state: State) -> str:
    return "tools" if wants_tools(state["messages"][-1]) else END


def build_graph():
    builder = StateGraph(State)
    builder.add_node("compact", compact)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "compact")
    builder.add_edge("compact", "agent")
    builder.add_conditional_edges("agent", route, ["tools", END])
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, read_file, scratch_workspace, write_file
    scratch_workspace()

    sample = [{"role": "user", "content": "hi"}]
    try:
        got = estimate_tokens(sample)
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if got != 8:
        print(f"[FAIL] TODO 1: estimate_tokens({sample}) should be 8, got {got}")
        return
    print("[PASS] TODO 1: estimate_tokens (about 4 characters per token)")

    chat = [{"role": "user", "content": "Read menu.md"},
            {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "read_file", "input": {"path": "menu.md"}}]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": read_file("menu.md") * 4}]},
            {"role": "assistant", "content": [{"type": "text", "text": "The menu has 5 items."}]}]
    try:
        share, empty = tool_result_share(chat), tool_result_share([])
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    want = estimate_tokens([chat[2]["content"][0]]) / estimate_tokens(chat)
    if not isinstance(share, float) or abs(share - want) > 1e-9 or empty != 0.0:
        print(f"[FAIL] TODO 2: tool_result_share should be {want:.3f} for the sample chat and 0.0 for [], got {share}, {empty}")
        return
    print(f"[PASS] TODO 2: tool_result_share -> {share:.0%} of this small chat is one tool result")

    cases = [(chat, True), (chat[:2], False), (chat[:3], False), ([], False)]
    for messages, want in cases:
        try:
            got = turn_finished(messages)
        except Exception as e:
            print(f"[FAIL] TODO 3: turn_finished crashed: {type(e).__name__}: {e}")
            return
        if bool(got) != want:
            print(f"[FAIL] TODO 3: turn_finished should be {want} when the last message is {messages[-1] if messages else 'missing'}")
            return
    print("[PASS] TODO 3: turn_finished only after a finished assistant answer")

    graph = build_graph()
    for i in (1, 2, 3):
        write_file(f"big{i}.txt", f"Report {i}: " + "sales went up. " * 140)

    def turn(thread, script, text):
        global client
        client = fake = FakeClaude(script)
        config = {"configurable": {"thread_id": thread}}
        return graph.invoke({"messages": [{"role": "user", "content": text}]}, config), fake

    try:
        state, _ = turn("small", [fake_text("Hello!")], "Hi")
        state, fake = turn("small", [fake_text("You said hi.")], "What did I say?")
    except Exception as e:
        print(f"[FAIL] TODO 4: a short chat crashed: {type(e).__name__}: {e}")
        return
    if state.get("compactions", 0) != 0 or len(state["messages"]) != 4:
        print(f"[FAIL] TODO 4: a short history (under TOKEN_LIMIT) must not be compacted; got {len(state['messages'])} "
              f"messages, {state.get('compactions')} compactions")
        return
    print("[PASS] TODO 4: a short history is left alone")

    try:
        state, _ = turn("big", [fake_tool_calls(("t1", "read_file", {"path": "big1.txt"}), ("t2", "read_file", {"path": "big2.txt"}),
                                                ("t3", "read_file", {"path": "big3.txt"})),
                                fake_text("All three reports say sales went up.")], "Read the three reports")
        before = len(state["messages"])
        state, fake = turn("big", [fake_text("SUMMARY: the user read big1-3.txt; sales went up."),
                                   fake_text("We talked about the three sales reports.")], "What did we talk about?")
    except Exception as e:
        print(f"[FAIL] TODO 4: compaction crashed: {type(e).__name__}: {e}")
        return
    asked = fake.requests[0]["messages"] if fake.requests else []
    if not asked or asked[-1] != {"role": "user", "content": SUMMARY_PROMPT} or len(asked) != before + 1:
        print(f"[FAIL] TODO 4: the first call should send the whole history ({before} messages) + the SUMMARY_PROMPT message")
        return
    want_first = {"role": "user", "content": "Summary of the conversation so far:\nSUMMARY: the user read big1-3.txt; "
                                             "sales went up.\n\nWhat did we talk about?"}
    sent = fake.requests[1]["messages"] if len(fake.requests) > 1 else []
    if sent != [want_first]:
        print(f"[FAIL] TODO 4: after compacting, Claude should get exactly ONE message:\n       {want_first}\n       got {sent[:2]}")
        print("       Hint: return Overwrite([...]) so the reducer replaces the list instead of appending")
        return
    if state.get("compactions") != 1 or len(state["messages"]) != 2:
        print(f"[FAIL] TODO 4: after compacting the state should hold 2 messages and compactions = 1, got "
              f"{len(state['messages'])} and {state.get('compactions')}")
        return
    print(f"[PASS] TODO 4: {before} messages (about {estimate_tokens(asked[:-1])} tokens) compacted into 1 summary message")
    print("\nModule 4 complete! Watch it compact for free:  .\\.venv\\Scripts\\python module4_context\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendHarnessClaude, real_client
    if pretend:
        client = PretendHarnessClaude()
        print("Using the PRETEND Claude: free and rule-based.")
    else:
        client = real_client()
    graph = build_graph()
    config = {"configurable": {"thread_id": "live-context"}}
    print(f"TOKEN_LIMIT is {TOKEN_LIMIT}. Read a few files ('read menu.md', 'read todo.md', 'read orders.csv'),\n"
          "then ask 'what did we talk about earlier?'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        state = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
        print(f"Claude: {last_text(state)}")
        print(f"   [context: {len(state['messages'])} messages, ~{estimate_tokens(state['messages'])} tokens, "
              f"{tool_result_share(state['messages']):.0%} tool results, compactions: {state.get('compactions', 0)}]\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
