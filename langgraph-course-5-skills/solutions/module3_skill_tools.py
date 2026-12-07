"""
SOLUTION: Module 3, skills that bring files and tools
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


def tools_for(state):
    offered = [LOAD_SKILL_TOOL, READ_FILE_TOOL]
    for name in state.get("loaded", []):
        offered += [tool for tool, function in SKILL_TOOLS[name]]
    return offered


def read_skill_file(loaded, skill_name, filename):
    if skill_name not in loaded:
        return f"Load the skill {skill_name!r} first.", True
    skill = CATALOG[skill_name]
    if filename not in skill["files"] or filename == "tools.py":
        return f"{skill_name} has no readable file {filename!r}. Files: {', '.join(skill['files'])}", True
    return (skill["folder"] / filename).read_text(encoding="utf-8"), False


def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM, tools=tools_for(state))
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


def tools(state: State) -> dict:
    loaded = list(state.get("loaded", []))
    newly_loaded, results = [], []
    for block in state["messages"][-1]["content"]:
        if block["type"] != "tool_use":
            continue
        name, args, error = block["name"], block["input"], False
        if name == "load_skill":
            skill = args["name"]
            if skill not in CATALOG:
                content, error = f"Unknown skill {skill!r}. Skills: {', '.join(CATALOG)}", True
            elif skill in loaded:
                content = f"{skill} is already loaded."
            else:
                content = CATALOG[skill]["instructions"]
                loaded.append(skill)
                newly_loaded.append(skill)
        elif name == "read_skill_file":
            content, error = read_skill_file(loaded, args["skill"], args["filename"])
        else:
            functions = {tool["name"]: function for s in loaded for tool, function in SKILL_TOOLS[s]}
            if name in functions:
                content = str(functions[name](**args))
            else:
                content, error = f"Tool {name!r} is not available. Load its skill first.", True
        result = {"type": "tool_result", "tool_use_id": block["id"], "content": content}
        if error:
            result["is_error"] = True
        results.append(result)
    return {"messages": [{"role": "user", "content": results}], "loaded": newly_loaded}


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
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    from course_helpers import FakeClaude, Nok, crash_line, expect, fake_text, fake_tool_calls, node_path, ready_made, run_todo_tests, solution
    sol = solution("module3_skill_tools")

    def run(thread, text, script):
        global client
        client = sol.client = fake = FakeClaude(script)
        graph = build_graph()
        config = {"configurable": {"thread_id": thread}}
        path = node_path(graph, {"messages": [{"role": "user", "content": text}]}, config)
        return path, graph.get_state(config).values, fake

    def todo1():
        before = [t["name"] for t in tools_for({"loaded": []}) or []]
        after = [t["name"] for t in tools_for({"loaded": ["shipping-calculator"]}) or []]
        expect(before == ["load_skill", "read_skill_file"] and after == ["load_skill", "read_skill_file", "calculate_shipping"],
               f"expected {['load_skill', 'read_skill_file']} then + ['calculate_shipping'], got {before} / {after}")
        return "calculate_shipping is offered only after shipping-calculator is loaded"

    def todo2():
        rates = (CATALOG["shipping-calculator"]["folder"] / "rates.md").read_text(encoding="utf-8")
        cases = [((["shipping-calculator"], "shipping-calculator", "rates.md"), (rates, False), "a listed file"),
                 (([], "shipping-calculator", "rates.md"), ("Load the skill 'shipping-calculator' first.", True), "a skill that isn't loaded"),
                 ((["returns-helper"], "returns-helper", "../../course_helpers.py"),
                  ("returns-helper has no readable file '../../course_helpers.py'. Files: policy.md", True), "a '../' path"),
                 ((["shipping-calculator"], "shipping-calculator", "tools.py"),
                  ("shipping-calculator has no readable file 'tools.py'. Files: rates.md, tools.py", True), "tools.py")]
        for args, want, label in cases:
            try:
                got = read_skill_file(*args)
            except Exception as e:
                raise Nok(f"crashed on {label}: {type(e).__name__}: {e}{crash_line(e)}")
            expect(tuple(got) == want if isinstance(got, (tuple, list)) else False,
                   f"on {label}: expected {want!r:.120}\n       got {got!r:.120}")
        return "read_skill_file reads listed files only ('../' paths and tools.py are refused)"

    def todo3():
        global client
        client = FakeClaude([fake_text("Hi!")])
        with ready_made(globals(), tools_for=sol.tools_for):
            out = agent({"messages": [{"role": "user", "content": "Hi"}], "loaded": []})
        expect(isinstance(out, dict) and isinstance(out.get("messages"), list) and out["messages"],
               f"agent should return {{'messages': [Claude's message as a dict]}}, got {out!r}")
        with ready_made(globals(), tools_for=sol.tools_for, tools=sol.tools):
            path, state, fake = run("s", "Shipping for a 30 dollar order?", [
                fake_tool_calls(("toolu_1", "load_skill", {"name": "shipping-calculator"})),
                fake_tool_calls(("toolu_2", "calculate_shipping", {"order_total": 30})),
                fake_text("Standard shipping is $4.90 and takes 3 to 5 business days.")])
        offered = [[t["name"] for t in r.get("tools", [])] for r in fake.requests]
        expect(offered[:2] == [["load_skill", "read_skill_file"], ["load_skill", "read_skill_file", "calculate_shipping"]],
               f"the agent should offer tools_for(state) on every call (system=SYSTEM). Offered: {offered}")
        expect(all(r.get("system") == SYSTEM for r in fake.requests), "the agent should send system=SYSTEM")
        return "after load_skill, the next call to Claude offers calculate_shipping"

    def todo4():
        with ready_made(globals(), agent=sol.agent, tools_for=sol.tools_for, read_skill_file=sol.read_skill_file):
            path, state, fake = run("s", "Shipping for a 30 dollar order?", [
                fake_tool_calls(("toolu_1", "load_skill", {"name": "shipping-calculator"})),
                fake_tool_calls(("toolu_2", "calculate_shipping", {"order_total": 30})),
                fake_text("Standard shipping is $4.90 and takes 3 to 5 business days.")])
            sent = fake.requests[2]["messages"][-1]["content"] if len(fake.requests) > 2 else None
            want = [{"type": "tool_result", "tool_use_id": "toolu_2", "content": "Standard: $4.90, arrives in 3 to 5 business days."}]
            expect(path == ["agent", "tools", "agent", "tools", "agent"] and sent == want,
                   f"expected calculate_shipping's answer {want}\n       got {sent} (path {path})")
            path, state, fake = run("t", "Express shipping?", [
                fake_tool_calls(("toolu_3", "calculate_shipping", {"order_total": 20, "express": True})),
                fake_text("Let me load the right skill first.")])
            sent = fake.requests[1]["messages"][-1]["content"] if len(fake.requests) > 1 else None
        want = [{"type": "tool_result", "tool_use_id": "toolu_3", "is_error": True,
                 "content": "Tool 'calculate_shipping' is not available. Load its skill first."}]
        expect(sent == want, f"a tool from a skill that isn't loaded: expected {want}\n       got {sent}")
        return "the skill's calculate_shipping runs once its skill is loaded, and is refused before that"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4)],
                   "Module 3 complete! Chat with your skill agent for free:\n  .\\.venv\\Scripts\\python module3_skill_tools\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module3_skill_tools\\exercise.py")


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
