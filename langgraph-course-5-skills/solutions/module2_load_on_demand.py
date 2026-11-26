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
