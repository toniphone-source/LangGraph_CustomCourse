"""
SOLUTION: Module 2, loading skills on demand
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
from skills_library import SKILLS_DIR, catalog_text, load_catalog   # Module 1, ready-made

client = None                       # filled in at the bottom: a fake, pretend or real Claude
CATALOG = load_catalog(SKILLS_DIR)  # {"brand-voice": {...}, "returns-helper": {...}, ...}
BASE_SYSTEM = ("You are the assistant of Cerro Verde Coffee, a small coffee shop. "
               "Keep answers short.")
# -----------------------------------------------------------------------------


def build_system_prompt(catalog):
    return (f"{BASE_SYSTEM}\n\nYou have these skills. When a request matches one, load it with the "
            f"load_skill tool first, then follow its instructions.\n{catalog_text(catalog)}")


LOAD_SKILL_TOOL = {
    "name": "load_skill",
    "description": ("Load a skill's full instructions. Call this BEFORE doing a task that matches a skill's "
                    "description, then follow the instructions it returns."),
    "input_schema": {
        "type": "object",
        "properties": {"name": {"type": "string", "description": "The skill's name, from the list of skills"}},
        "required": ["name"],
    },
}


class State(TypedDict):
    messages: Annotated[list, operator.add]
    loaded: Annotated[list, operator.add]


def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=build_system_prompt(CATALOG), tools=[LOAD_SKILL_TOOL])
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
        result = {"type": "tool_result", "tool_use_id": block["id"], "content": content}
        if error:
            result["is_error"] = True
        results.append(result)
    return {"messages": [{"role": "user", "content": results}], "loaded": newly_loaded}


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
    import skills_library as ref
    from course_helpers import FakeClaude, expect, fake_text, fake_tool_calls, node_path, ready_made, run_todo_tests, solution
    sol = solution("module2_load_on_demand")
    question = {"role": "user", "content": "I want to return a bag"}

    def tool_use(tid, name):
        return {"role": "assistant", "content": [{"type": "tool_use", "id": tid, "name": "load_skill", "input": {"name": name}}]}

    def todo1():
        got, want = build_system_prompt(CATALOG), ref.build_system_prompt(CATALOG)
        expect(got == want, f"expected:\n{want}\n       got:\n{got}")
        return "the system prompt has the catalog, and none of the full instructions"

    def todo2():
        schema = LOAD_SKILL_TOOL.get("input_schema", {}) if isinstance(LOAD_SKILL_TOOL, dict) else {}
        expect(isinstance(LOAD_SKILL_TOOL, dict) and LOAD_SKILL_TOOL.get("name") == "load_skill" and LOAD_SKILL_TOOL.get("description")
               and schema.get("properties", {}).get("name", {}).get("type") == "string" and schema.get("required") == ["name"],
               "LOAD_SKILL_TOOL needs name 'load_skill', a description and a required string 'name'")
        return "load_skill tool described"

    def todo3():
        global client
        client = fake = FakeClaude([fake_text("Is the bag opened or unopened?")])
        with ready_made(globals(), build_system_prompt=ref.build_system_prompt, LOAD_SKILL_TOOL=ref.LOAD_SKILL_TOOL):
            out = agent({"messages": [question], "loaded": []})
        request = fake.requests[0] if fake.requests else {}
        expect(request, "agent must call Claude: call_claude(client, state['messages'], system=..., tools=...)")
        expect(request.get("system") == ref.build_system_prompt(CATALOG) and [t.get("name") for t in request.get("tools", [])] == ["load_skill"],
               "agent must send system=build_system_prompt(CATALOG) and tools=[LOAD_SKILL_TOOL]")
        expect(request.get("messages") == [question], "agent must send ALL the messages: state['messages']")
        want = {"messages": [{"role": "assistant", "content": [{"type": "text", "text": "Is the bag opened or unopened?"}]}]}
        expect(out == want, f"agent should return {want}\n       got {out}")
        return "agent sends the catalog prompt and the load_skill tool, and returns Claude's message"

    def todo4():
        cases = [("a first load", {"messages": [question, tool_use("toolu_1", "returns-helper")], "loaded": []}),
                 ("loading it again", {"messages": [question, tool_use("toolu_2", "returns-helper")], "loaded": ["returns-helper"]}),
                 ("an unknown skill", {"messages": [question, tool_use("toolu_3", "pizza")], "loaded": []})]
        for label, state in cases:
            got, want = tools(state), sol.tools(state)
            expect(got == want, f"for {label} tools(state) should return\n       {want!r:.300}\n       got\n       {got!r:.300}")
        return "load_skill returns the instructions once, says 'already loaded' the second time, and lists the skills for a typo"

    def todo5():
        expect(route({"messages": [tool_use("t", "x")]}) == "tools" and route({"messages": [{"role": "assistant",
               "content": [{"type": "text", "text": "hi"}]}]}) == END,
               "route: 'tools' when the last message has a tool_use block, else END")
        with ready_made(globals(), agent=sol.agent, tools=sol.tools):
            graph = build_graph()
        expect(getattr(graph, "checkpointer", None) is not None, "compile WITH a checkpointer: builder.compile(checkpointer=InMemorySaver())")
        global client
        client = sol.client = FakeClaude([fake_tool_calls(("toolu_1", "load_skill", {"name": "returns-helper"})),
                                          fake_text("Is the bag opened or unopened?")])
        config = {"configurable": {"thread_id": "check"}}
        path = node_path(graph, {"messages": [question]}, config)
        loaded = graph.get_state(config).values.get("loaded")
        expect(path == ["agent", "tools", "agent"] and loaded == ["returns-helper"],
               f"the graph should go agent -> tools -> agent and remember loaded = ['returns-helper']; got {path}, loaded {loaded}")
        return "route and the graph: agent -> tools -> agent, with a checkpointer"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4), (5, todo5)],
                   "Module 2 complete! Chat with your skill agent for free:\n  .\\.venv\\Scripts\\python module2_load_on_demand\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module2_load_on_demand\\exercise.py")


def live(pretend=False):
    global client
    from course_helpers import PretendSkillClaude, real_client
    if pretend:
        client = PretendSkillClaude()
        print("Using the PRETEND Claude: free and rule-based. It loads the skill that best matches your words.")
    else:
        client = real_client()
    graph = build_graph()
    config = {"configurable": {"thread_id": "live-skills"}}
    print(f"Skills: {', '.join(CATALOG)}. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
        print(f"Claude: {last_text(result)}")
        print(f"   [loaded: {', '.join(result.get('loaded', [])) or 'nothing yet'}]\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
