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
    global client
    import skills_library as ref
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path

    try:
        prompt = build_system_prompt(CATALOG)
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if prompt != ref.build_system_prompt(CATALOG):
        print(f"[FAIL] TODO 1: expected:\n{ref.build_system_prompt(CATALOG)}\n       got:\n{prompt}")
        return
    print("[PASS] TODO 1: the system prompt has the catalog, and none of the full instructions")

    schema = LOAD_SKILL_TOOL.get("input_schema", {})
    if not (LOAD_SKILL_TOOL.get("name") == "load_skill" and LOAD_SKILL_TOOL.get("description")
            and schema.get("properties", {}).get("name", {}).get("type") == "string" and schema.get("required") == ["name"]):
        print(f"[FAIL] TODO 2: LOAD_SKILL_TOOL needs name 'load_skill', a description and a required string 'name'")
        return
    print("[PASS] TODO 2: load_skill tool described")

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return
    if graph.checkpointer is None:
        print("[FAIL] TODO 5: compile WITH a checkpointer")
        return

    def run(thread, text, script):
        global client
        client = fake = FakeClaude(script)
        config = {"configurable": {"thread_id": thread}}
        path = node_path(graph, {"messages": [{"role": "user", "content": text}]}, config)
        state = graph.get_state(config).values
        sent = fake.requests[1]["messages"][-1]["content"] if len(fake.requests) > 1 else None
        return path, state, fake, sent

    try:
        path, state, fake, sent = run("a", "I want to return a bag", [
            fake_tool_calls(("toolu_1", "load_skill", {"name": "returns-helper"})),
            fake_text("Is the bag opened or unopened?"),
        ])
    except Exception as e:
        print(f"[FAIL] Loading a skill crashed: {type(e).__name__}: {e}")
        return
    request = fake.requests[0] if fake.requests else {}
    if request.get("system") != ref.build_system_prompt(CATALOG) or [t.get("name") for t in request.get("tools", [])] != ["load_skill"]:
        print("[FAIL] TODO 3: agent must send system=build_system_prompt(CATALOG) and tools=[LOAD_SKILL_TOOL]")
        return
    want = [{"type": "tool_result", "tool_use_id": "toolu_1", "content": CATALOG["returns-helper"]["instructions"]}]
    if path == ["agent", "tools", "agent"] and sent == want and state.get("loaded") == ["returns-helper"]:
        print("[PASS] load_skill('returns-helper') -> its instructions came back, and loaded = ['returns-helper']")
    else:
        print(f"[FAIL] loading returns-helper: path {path}, loaded {state.get('loaded')}")
        print(f"       sent back {sent!r:.160}")
        print("       Hint: TODO 4 (content = CATALOG[name]['instructions'], return 'loaded': [name])")
        return

    ok = True
    try:
        path, state, fake, sent = run("a", "And for an opened bag?", [
            fake_tool_calls(("toolu_2", "load_skill", {"name": "returns-helper"})),
            fake_text("Opened bags: 14 days, 50% refund."),
        ])
    except Exception as e:
        print(f"[FAIL] Loading a skill twice crashed: {type(e).__name__}: {e}")
        return
    if sent == [{"type": "tool_result", "tool_use_id": "toolu_2", "content": "returns-helper is already loaded."}] \
            and state.get("loaded") == ["returns-helper"]:
        print("[PASS] loading it again in the same conversation -> 'returns-helper is already loaded.'")
    else:
        print(f"[FAIL] second load should answer 'returns-helper is already loaded.' and keep loaded = ['returns-helper']")
        print(f"       sent back {sent!r:.160}, loaded {state.get('loaded')}")
        ok = False

    try:
        path, state, fake, sent = run("b", "Make me a pizza", [
            fake_tool_calls(("toolu_3", "load_skill", {"name": "pizza"})),
            fake_text("Sorry, I can't help with pizza."),
        ])
    except Exception as e:
        print(f"[FAIL] An unknown skill crashed: {type(e).__name__}: {e}")
        return
    want = [{"type": "tool_result", "tool_use_id": "toolu_3", "is_error": True,
             "content": "Unknown skill 'pizza'. Skills: brand-voice, returns-helper, shipping-calculator"}]
    if sent == want and not state.get("loaded"):
        print("[PASS] an unknown skill -> an error that lists the real skills")
    else:
        print(f"[FAIL] unknown skill: expected {want}\n       got {sent}")
        ok = False

    if ok:
        print("\nModule 2 complete! Chat with your skill agent for free:")
        print("  .\\.venv\\Scripts\\python module2_load_on_demand\\exercise.py fake")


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
