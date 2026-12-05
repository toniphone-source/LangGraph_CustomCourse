"""
Module 1: The agent loop, with a budget
                 +-------------------+
                 v                   |
    START --> agent ---(tool_use, steps < MAX_STEPS)---> tools
                 |
                 +---(tool_use, steps = MAX_STEPS)---> budget --> END
                 +---(no tool_use)---> END

Self-check (free, fake Claude):    .venv/Scripts/python module1_agent_loop/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python module1_agent_loop/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module1_agent_loop/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from course_helpers import FUNCTIONS, PRICE_PER_MTOK, SPECS, call_claude, last_text

client = None                       # filled in at the bottom: a fake, pretend or real Claude
MAX_STEPS = 5                       # the budget: at most 5 Claude calls per question
SYSTEM = "You are the file assistant of Cerro Verde Coffee. Use the tools to answer. Keep answers short."
TOOL_SPECS = [SPECS["list_files"], SPECS["read_file"]]


class State(TypedDict):
    messages: Annotated[list, operator.add]
    steps: int                                   # Claude calls made for this question
    input_tokens: Annotated[int, operator.add]   # running totals: each node returns only the NEW tokens
    output_tokens: Annotated[int, operator.add]
    stop: str                                    # why the run ended: "done", "budget", "max_tokens", "refusal"


def tools(state: State) -> dict:
    """Runs every tool Claude asked for (Module 2 makes this robust)."""
    results = []
    for block in state["messages"][-1]["content"]:
        if block["type"] == "tool_use":
            output = FUNCTIONS[block["name"]](**block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": output})
    return {"messages": [{"role": "user", "content": results}]}
# -----------------------------------------------------------------------------


# TODO 1: stop_label(stop_reason) -> the label we store in state["stop"]
#   "end_turn" -> "done",  "tool_use" -> "" (not stopped: the loop goes on),
#   anything else (e.g. "max_tokens", "refusal") -> the same text
#   HINT: a dict lookup with .get(stop_reason, stop_reason)
#   EXAMPLE
#     stop_label("end_turn")   -> "done"
#     stop_label("tool_use")   -> ""
#     stop_label("max_tokens") -> "max_tokens"
def stop_label(stop_reason):
    if stop_reason == "end_turn":
        return "done"
    elif stop_reason == "tool_use":
        return ""
    return stop_reason

# TODO 2: agent: call Claude with ALL messages, system=SYSTEM and tools=TOOL_SPECS. Return:
#   - "messages": ONE assistant message (content = [b.to_dict() for b in response.content], as always)
#   - "steps": one more than before
#   - "input_tokens" / "output_tokens": the tokens of THIS call (response.usage.input_tokens, ...output_tokens)
#   - "stop": stop_label(response.stop_reason)
#   EXAMPLE
#     input state:  {"messages": [{"role": "user", "content": "Which files are there?"}], "steps": 0, ...}
#     returns:      {"messages": [{"role": "assistant", "content": [{"type": "tool_use", "name": "list_files", ...}]}],
#                    "steps": 1, "input_tokens": 512, "output_tokens": 48, "stop": ""}
def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM, tools=TOOL_SPECS)
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}], "steps" : state["steps"]+1,"input_tokens" : response.usage.input_tokens,"output_tokens" : response.usage.output_tokens,"stop": stop_label(response.stop_reason)}


# TODO 3: route: where to go after agent
#   - the last message has a "tool_use" block AND steps < MAX_STEPS  -> "tools"
#   - the last message has a "tool_use" block AND steps >= MAX_STEPS -> "budget"
#   - no tool_use                                                     -> END
#   EXAMPLE
#     last message has tool_use, steps 2 -> "tools"
#     last message has tool_use, steps 5 -> "budget"
#     last message is only text          -> END
def route(state: State) -> str:
    wants_tools = any(b["type"] == "tool_use" for b in state["messages"][-1]["content"])
    if not wants_tools:
        return END
    return "tools" if state["steps"] < MAX_STEPS else "budget"
    
    


# TODO 4: budget: Claude asked for tools but the budget is used up. Every tool_use needs a tool_result
#   (or the next call to Claude fails), so answer each one WITHOUT running it:
#     {"type": "tool_result", "tool_use_id": <id>, "is_error": True,
#      "content": f"Not run: the step budget ({MAX_STEPS} Claude calls) ran out."}
#   Return {"messages": [ <one user message with those results> ], "stop": "budget"}
#   EXAMPLE
#     last message: [{"type": "tool_use", "id": "toolu_9", "name": "list_files", "input": {}}]
#     returns: {"messages": [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_9",
#               "is_error": True, "content": "Not run: the step budget (5 Claude calls) ran out."}]}], "stop": "budget"}
def budget(state: State) -> dict:
    results = []
    last = state["messages"][-1]["content"]
    for block in last:
        if block["type"] == "tool_use":
            results.append({"type": "tool_result", "tool_use_id": block["id"],"is_error": True, "content": "Not run: the step budget (5 Claude calls) ran out."})
    return {"messages": [{"role": "user", "content": results}], "stop": "budget"}



# TODO 5: cost_dollars(state) -> what the run cost, in dollars
#   input_tokens * PRICE_PER_MTOK["input"] / 1_000_000  +  output_tokens * PRICE_PER_MTOK["output"] / 1_000_000
#   EXAMPLE
#     cost_dollars({"input_tokens": 1_000_000, "output_tokens": 100_000}) -> 6.0   (4.00 + 2.00)
def cost_dollars(state) -> float:
    input_tokens= state["input_tokens"]
    output_tokens= state["output_tokens"]
    cost=input_tokens * PRICE_PER_MTOK["input"] / 1_000_000  +  output_tokens * PRICE_PER_MTOK["output"] / 1_000_000
    return cost

# TODO 6: build_graph: nodes "agent", "tools", "budget"; START -> agent;
#   conditional edges from agent with route (possible targets ["tools", "budget", END]);
#   tools -> agent; budget -> END. Compile (no checkpointer needed in this module).
def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_node("budget", budget)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    builder.add_edge("budget", END)    
    return builder.compile()


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path, scratch_workspace
    scratch_workspace()

    try:
        labels = [stop_label(s) for s in ("end_turn", "tool_use", "max_tokens", "refusal")]
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if labels != ["done", "", "max_tokens", "refusal"]:
        print(f"[FAIL] TODO 1: stop_label gave {labels}, expected ['done', '', 'max_tokens', 'refusal']")
        return
    print("[PASS] TODO 1: stop_label")

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] TODO 6: the graph could not be built: {type(e).__name__}: {e}")
        return

    # A normal run: one tool, then an answer
    try:
        client = fake = FakeClaude([fake_tool_calls(("toolu_1", "list_files", {}), input_tokens=400, output_tokens=30),
                                    fake_text("There are 6 files.", input_tokens=600, output_tokens=20)])
        state = graph.invoke({"messages": [{"role": "user", "content": "Which files are there?"}], "steps": 0})
    except Exception as e:
        print(f"[FAIL] A normal run crashed: {type(e).__name__}: {e}")
        return
    first = fake.requests[0] if fake.requests else {}
    if first.get("system") != SYSTEM or [t.get("name") for t in first.get("tools", [])] != ["list_files", "read_file"]:
        print("[FAIL] TODO 2: agent must send system=SYSTEM and tools=TOOL_SPECS")
        return
    got = (state.get("steps"), state.get("input_tokens"), state.get("output_tokens"), state.get("stop"))
    if got != (2, 1000, 50, "done"):
        print(f"[FAIL] TODO 2: after 2 Claude calls expected steps 2, input_tokens 1000, output_tokens 50, stop 'done'")
        print(f"       got steps {got[0]}, input_tokens {got[1]}, output_tokens {got[2]}, stop {got[3]!r}")
        print("       Hint: return only THIS call's tokens; the operator.add reducer adds them up")
        return
    print("[PASS] TODO 2: a normal run -> steps 2, tokens 1000 in / 50 out, stop 'done'")

    # A run that never stops asking for tools
    try:
        client = fake = FakeClaude([fake_tool_calls((f"toolu_{i}", "list_files", {})) for i in range(MAX_STEPS)])
        path = node_path(graph, {"messages": [{"role": "user", "content": "Keep listing forever"}], "steps": 0})
        client = fake = FakeClaude([fake_tool_calls((f"toolu_{i}", "list_files", {})) for i in range(MAX_STEPS)])
        state = graph.invoke({"messages": [{"role": "user", "content": "Keep listing forever"}], "steps": 0})
    except RuntimeError as e:
        print(f"[FAIL] TODO 3: the loop didn't stop after {MAX_STEPS} Claude calls ({e})")
        return
    except Exception as e:
        print(f"[FAIL] The endless run crashed: {type(e).__name__}: {e}")
        return
    want_path = ["agent", "tools"] * (MAX_STEPS - 1) + ["agent", "budget"]
    if path != want_path:
        print(f"[FAIL] TODO 3: expected path {want_path}\n       got {path}")
        return
    print(f"[PASS] TODO 3: an endless tool loop stops after {MAX_STEPS} Claude calls and goes to budget")
    last = state["messages"][-1]
    want = [{"type": "tool_result", "tool_use_id": f"toolu_{MAX_STEPS - 1}", "is_error": True,
             "content": f"Not run: the step budget ({MAX_STEPS} Claude calls) ran out."}]
    if last.get("role") != "user" or last.get("content") != want or state.get("stop") != "budget":
        print(f"[FAIL] TODO 4: expected a last user message with {want} and stop 'budget'")
        print(f"       got {last}, stop {state.get('stop')!r}")
        return
    print("[PASS] TODO 4: the unanswered tool_use gets an error tool_result, stop = 'budget'")

    try:
        cost = cost_dollars({"input_tokens": 1_000_000, "output_tokens": 100_000})
    except Exception as e:
        print(f"[FAIL] TODO 5 crashed: {type(e).__name__}: {e}")
        return
    if not isinstance(cost, (int, float)) or abs(cost - 6.0) > 1e-9:
        print(f"[FAIL] TODO 5: 1,000,000 input + 100,000 output tokens should cost 6.0 dollars, got {cost}")
        return
    print("[PASS] TODO 5: cost_dollars (1M input + 100k output tokens = $6.00)")

    try:
        client = FakeClaude([fake_text("The menu has 5 ite", stop_reason="max_tokens")])
        state = graph.invoke({"messages": [{"role": "user", "content": "Read menu.md"}], "steps": 0})
    except Exception as e:
        print(f"[FAIL] A cut-off reply crashed: {type(e).__name__}: {e}")
        return
    if state.get("stop") != "max_tokens":
        print(f"[FAIL] a reply cut off by max_tokens should end the run with stop 'max_tokens', got {state.get('stop')!r}")
        return
    print("[PASS] a reply cut off by max_tokens ends the run with stop = 'max_tokens'")
    print("\nModule 1 complete! Try the budget for free:  .\\.venv\\Scripts\\python module1_agent_loop\\exercise.py fake")
    print("   then type: list the files forever")


def live(pretend=False):
    global client
    from course_helpers import PretendHarnessClaude, real_client
    if pretend:
        client = PretendHarnessClaude()
        print("Using the PRETEND Claude: free and rule-based. Say 'forever' to watch the budget stop it.")
    else:
        client = real_client()
    graph = build_graph()
    print("Ask about the workspace files (e.g. 'list the files', 'read menu.md'). Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        state = graph.invoke({"messages": [{"role": "user", "content": text}], "steps": 0})
        print(f"Claude: {last_text(state) or '(no answer: the run stopped first)'}")
        print(f"   [stop: {state['stop']}, steps: {state['steps']}, tokens: {state['input_tokens']} in / "
              f"{state['output_tokens']} out, cost: ${cost_dollars(state):.4f}]\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
