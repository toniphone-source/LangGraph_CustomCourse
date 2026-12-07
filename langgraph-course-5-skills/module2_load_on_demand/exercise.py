"""
Module 2: Loading skills on demand
                 +-------------------+
                 v                   |
    START --> agent -------------> tools     (tools: load_skill(name) -> the skill's instructions)
                 |
                 +--> END

Self-check (free, fake Claude):    .venv/Scripts/python module2_load_on_demand/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python module2_load_on_demand/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module2_load_on_demand/exercise.py live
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


# TODO 1: build_system_prompt(catalog) -> str, exactly:
#   BASE_SYSTEM + "\n\nYou have these skills. When a request matches one, load it with the "
#   "load_skill tool first, then follow its instructions.\n" + catalog_text(catalog)
#   EXAMPLE
#     build_system_prompt(CATALOG)   prints as:
#         You are the assistant of Cerro Verde Coffee, a small coffee shop. Keep answers short.
#
#         You have these skills. When a request matches one, load it with the load_skill tool first, then follow its instructions.
#         - brand-voice: Write replies in Cerro Verde Coffee's friendly brand voice. Use when ...
#         - returns-helper: Explain the return and refund policy ... Use when ...
#         - shipping-calculator: Calculate the shipping cost and delivery time of an order. Use when ...
def build_system_prompt(catalog):
    pass


# TODO 2: describe the load_skill tool
#   name "load_skill", a description that says to call it BEFORE doing a task that matches a
#   skill's description, and one required string input "name"
#   EXAMPLE
#     (not a function, a description) Once Claude has it, Claude asks for a skill with a block like:
#         {"type": "tool_use", "id": "toolu_01", "name": "load_skill", "input": {"name": "returns-helper"}}
LOAD_SKILL_TOOL = {}


class State(TypedDict):
    messages: Annotated[list, operator.add]
    loaded: Annotated[list, operator.add]     # names of the skills loaded so far


# TODO 3: agent: call Claude with ALL messages, system=build_system_prompt(CATALOG) and
#   tools=[LOAD_SKILL_TOOL]; return ONE assistant message (as always)
#   EXAMPLE
#     input state:  {"messages": [{"role": "user", "content": "Can I return an opened bag?"}], "loaded": []}
#     returns:      {"messages": [{"role": "assistant", "content": [
#                       {"type": "tool_use", "id": "toolu_01", "name": "load_skill", "input": {"name": "returns-helper"}}]}]}
#     (Claude's exact reply varies; content is the list of blocks from response.content, as dicts)
def agent(state: State) -> dict:
    pass


# TODO 4: tools: for every "tool_use" block named "load_skill" (name = block["input"]["name"]):
#   - not in CATALOG      -> content f"Unknown skill {name!r}. Skills: {', '.join(CATALOG)}", plus "is_error": True
#   - already loaded      -> content f"{name} is already loaded."
#   - otherwise           -> content CATALOG[name]["instructions"], and remember the name as newly loaded
#   Return {"messages": [ <one user message with all tool_results> ], "loaded": <list of NEWLY loaded names>}
#   HINT: "already loaded" = in state.get("loaded", []) OR loaded earlier in this same loop
#   EXAMPLE
#     input state: last message has {"type": "tool_use", "id": "toolu_01", "name": "load_skill",
#                                     "input": {"name": "returns-helper"}},   "loaded": []
#     returns:  {"messages": [{"role": "user", "content": [
#                   {"type": "tool_result", "tool_use_id": "toolu_01",
#                    "content": "# Returns helper\n\n1. Read policy.md (with the read_skill_file tool) ..."}]}],
#                "loaded": ["returns-helper"]}
#     Same block but "loaded": ["returns-helper"] already  -> content "returns-helper is already loaded.", "loaded": []
#     "input": {"name": "pizza"}  -> content "Unknown skill 'pizza'. Skills: brand-voice, returns-helper, shipping-calculator",
#                                    "is_error": True,  "loaded": []
def tools(state: State) -> dict:
    pass


# TODO 5: route ("tools" if the last message has a tool_use block, else END) and build the graph
#   START -> agent, conditional edge from agent, tools -> agent, WITH a checkpointer
#   EXAMPLE
#     last message has a {"type": "tool_use", ...} block   -> "tools"
#     last message has only text blocks                     -> END
#     graph = build_graph()
#     graph.invoke({"messages": [{"role": "user", "content": "Can I return an opened bag?"}]},
#                  {"configurable": {"thread_id": "t1"}})["loaded"]          -> ["returns-helper"]
def route(state: State) -> str:
    pass


def build_graph():
    builder = StateGraph(State)

    return builder.compile()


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
