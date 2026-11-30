"""
Module 3: Skills that bring files and tools
    The same loop as Module 2, but the tools offered to Claude now DEPEND ON THE STATE:
    every loaded skill adds its own tools.

Self-check (free, fake Claude):    .venv/Scripts/python module3_skill_tools/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python module3_skill_tools/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module3_skill_tools/exercise.py live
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
from skills_library import (LOAD_SKILL_TOOL, READ_FILE_TOOL, SKILLS_DIR,   # Modules 1-2, ready-made
                            build_system_prompt, load_catalog, load_skill_tools)

client = None
CATALOG = load_catalog(SKILLS_DIR)
SYSTEM = build_system_prompt(CATALOG)
# Every skill's tools: {"shipping-calculator": [(tool_description, function)], "brand-voice": [], ...}
SKILL_TOOLS = {name: load_skill_tools(skill) for name, skill in CATALOG.items()}
# -----------------------------------------------------------------------------


class State(TypedDict):
    messages: Annotated[list, operator.add]
    loaded: Annotated[list, operator.add]


# TODO 1: tools_for(state) -> the list of tool descriptions to offer Claude right now
#   always LOAD_SKILL_TOOL and READ_FILE_TOOL, plus the descriptions of every LOADED skill's tools
#   HINT: for name in state.get("loaded", []): offered += [tool for tool, function in SKILL_TOOLS[name]]
#   EXAMPLE
#     tools_for({"messages": [...], "loaded": []})
#     -> [LOAD_SKILL_TOOL, READ_FILE_TOOL]                                  names: load_skill, read_skill_file
#     tools_for({"messages": [...], "loaded": ["shipping-calculator"]})
#     -> [LOAD_SKILL_TOOL, READ_FILE_TOOL, {"name": "calculate_shipping", "description": ..., "input_schema": ...}]
def tools_for(state):
    pass


# TODO 2: read_skill_file(loaded, skill_name, filename) -> (content, is_error)
#   - skill_name not in loaded                        -> (f"Load the skill {skill_name!r} first.", True)
#   - filename not in CATALOG[skill_name]["files"],
#     or filename == "tools.py" (code, not reading)   -> (f"{skill_name} has no readable file {filename!r}. "
#                                                         f"Files: {', '.join(<the skill's files>)}", True)
#   - otherwise -> (the file's text, False)
#   HINT: the file is CATALOG[skill_name]["folder"] / filename ; .read_text(encoding="utf-8")
#   EXAMPLE
#     read_skill_file(["returns-helper"], "returns-helper", "policy.md")
#     -> ("# Return policy\n\n- Unopened bags: return within 30 days of delivery for a full refund. ...", False)
#     read_skill_file([], "returns-helper", "policy.md")
#     -> ("Load the skill 'returns-helper' first.", True)
#     read_skill_file(["shipping-calculator"], "shipping-calculator", "tools.py")
#     -> ("shipping-calculator has no readable file 'tools.py'. Files: rates.md, tools.py", True)
def read_skill_file(loaded, skill_name, filename):
    pass


# TODO 3: agent: like Module 2, but tools=tools_for(state)   (system=SYSTEM)
#   EXAMPLE
#     input state:  {"messages": [..., <the tool_result of load_skill("shipping-calculator")>],
#                    "loaded": ["shipping-calculator"]}
#     Claude is called with tools=tools_for(state)  (load_skill, read_skill_file AND calculate_shipping) and
#     returns:      {"messages": [{"role": "assistant", "content": [
#                       {"type": "tool_use", "id": "toolu_02", "name": "calculate_shipping",
#                        "input": {"order_total": 25, "express": False}}]}]}
def agent(state: State) -> dict:
    pass


# TODO 4: tools: for every tool_use block, depending on block["name"]:
#   "load_skill"       -> exactly like Module 2 (unknown / already loaded / instructions + newly loaded)
#   "read_skill_file"  -> content, is_error = read_skill_file(loaded, args["skill"], args["filename"])
#   anything else      -> look for a function with that name among the LOADED skills' tools:
#                           found     -> content = str(function(**args))
#                           not found -> f"Tool {name!r} is not available. Load its skill first." (error)
#   Every result: {"type": "tool_result", "tool_use_id": ..., "content": ...} plus "is_error": True on errors.
#   Return {"messages": [ <one user message> ], "loaded": <newly loaded names>}
#   HINT: start with  loaded = list(state.get("loaded", []))  and append to it as skills load, so a
#         skill loaded earlier in the SAME reply already counts for the tools after it
#   HINT: functions = {tool["name"]: function for s in loaded for tool, function in SKILL_TOOLS[s]}
#   EXAMPLE
#     input: "loaded": ["shipping-calculator"], last message has
#         {"type": "tool_use", "id": "toolu_02", "name": "calculate_shipping", "input": {"order_total": 25}}
#     returns:  {"messages": [{"role": "user", "content": [
#                   {"type": "tool_result", "tool_use_id": "toolu_02",
#                    "content": "Standard: $4.90, arrives in 3 to 5 business days."}]}],
#                "loaded": []}                                  (nothing NEWLY loaded in this step)
#     Same block with "loaded": []  -> content "Tool 'calculate_shipping' is not available. Load its skill first.",
#                                      "is_error": True
def tools(state: State) -> dict:
    pass


# Done for you (same as Module 2)
def route(state: State) -> str:
    return "tools" if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]) else END


def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path

    try:
        before = [t["name"] for t in tools_for({"loaded": []})]
        after = [t["name"] for t in tools_for({"loaded": ["shipping-calculator"]})]
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if before == ["load_skill", "read_skill_file"] and after == ["load_skill", "read_skill_file", "calculate_shipping"]:
        print("[PASS] TODO 1: calculate_shipping is offered only after shipping-calculator is loaded")
    else:
        print(f"[FAIL] TODO 1: expected {['load_skill', 'read_skill_file']} then + ['calculate_shipping'], got {before} / {after}")
        return

    rates = (CATALOG["shipping-calculator"]["folder"] / "rates.md").read_text(encoding="utf-8")
    cases = [
        ((["shipping-calculator"], "shipping-calculator", "rates.md"), (rates, False), "a listed file"),
        (([], "shipping-calculator", "rates.md"), ("Load the skill 'shipping-calculator' first.", True), "a skill that isn't loaded"),
        ((["returns-helper"], "returns-helper", "../../course_helpers.py"),
         ("returns-helper has no readable file '../../course_helpers.py'. Files: policy.md", True), "a '../' path"),
        ((["shipping-calculator"], "shipping-calculator", "tools.py"),
         ("shipping-calculator has no readable file 'tools.py'. Files: rates.md, tools.py", True), "tools.py"),
    ]
    for args, want, label in cases:
        try:
            got = read_skill_file(*args)
        except Exception as e:
            print(f"[FAIL] TODO 2 crashed on {label}: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 2 on {label}: expected {want!r:.120}\n       got {got!r:.120}")
            return
    print("[PASS] TODO 2: read_skill_file reads listed files only ('../' paths and tools.py are refused)")

    graph = build_graph()

    def run(thread, text, script):
        global client
        client = fake = FakeClaude(script)
        config = {"configurable": {"thread_id": thread}}
        path = node_path(graph, {"messages": [{"role": "user", "content": text}]}, config)
        return path, graph.get_state(config).values, fake

    try:
        path, state, fake = run("s", "Shipping for a 30 dollar order?", [
            fake_tool_calls(("toolu_1", "load_skill", {"name": "shipping-calculator"})),
            fake_tool_calls(("toolu_2", "calculate_shipping", {"order_total": 30})),
            fake_text("Standard shipping is $4.90 and takes 3 to 5 business days."),
        ])
    except Exception as e:
        print(f"[FAIL] The shipping conversation crashed: {type(e).__name__}: {e}")
        return
    offered = [[t["name"] for t in r.get("tools", [])] for r in fake.requests]
    if offered[:2] != [["load_skill", "read_skill_file"], ["load_skill", "read_skill_file", "calculate_shipping"]]:
        print(f"[FAIL] TODO 3: the agent should offer tools_for(state) on every call. Offered: {offered}")
        return
    print("[PASS] TODO 3: after load_skill, the next call to Claude offers calculate_shipping")
    sent = fake.requests[2]["messages"][-1]["content"] if len(fake.requests) > 2 else None
    want = [{"type": "tool_result", "tool_use_id": "toolu_2", "content": "Standard: $4.90, arrives in 3 to 5 business days."}]
    if path == ["agent", "tools", "agent", "tools", "agent"] and sent == want:
        print("[PASS] TODO 4: the skill's calculate_shipping ran and its answer went back to Claude")
    else:
        print(f"[FAIL] TODO 4: expected calculate_shipping's answer {want}\n       got {sent} (path {path})")
        return

    try:
        path, state, fake = run("t", "Express shipping?", [
            fake_tool_calls(("toolu_3", "calculate_shipping", {"order_total": 20, "express": True})),
            fake_text("Let me load the right skill first."),
        ])
    except Exception as e:
        print(f"[FAIL] A tool from an unloaded skill crashed: {type(e).__name__}: {e}")
        return
    sent = fake.requests[1]["messages"][-1]["content"] if len(fake.requests) > 1 else None
    want = [{"type": "tool_result", "tool_use_id": "toolu_3", "is_error": True,
             "content": "Tool 'calculate_shipping' is not available. Load its skill first."}]
    if sent == want:
        print("[PASS] TODO 4: a tool from a skill that isn't loaded is refused with a helpful error")
    else:
        print(f"[FAIL] TODO 4: expected {want}\n       got {sent}")
        return

    print("\nModule 3 complete! Chat with your skill agent for free:")
    print("  .\\.venv\\Scripts\\python module3_skill_tools\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendSkillClaude, real_client
    if pretend:
        client = PretendSkillClaude()
        print("Using the PRETEND Claude: free and rule-based. It loads the best-matching skill and uses its tools.")
    else:
        client = real_client()
    graph = build_graph()
    config = {"configurable": {"thread_id": "live-skills"}}
    print(f"Skills: {', '.join(CATALOG)}. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        for step in graph.stream({"messages": [{"role": "user", "content": text}]}, config, stream_mode="updates"):
            for block in (step.get("agent") or {}).get("messages", [{}])[0].get("content", []):
                if block.get("type") == "tool_use":
                    print(f"   [{block['name']}({block['input']})]")
        state = graph.get_state(config).values
        print(f"Claude: {last_text(state)}")
        print(f"   [loaded: {', '.join(state.get('loaded', [])) or 'nothing yet'}]\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
