"""
SOLUTION: Module 2, a tool runner that never crashes
    START --> agent <--> tools      tools = run_tool() for EVERY tool_use block, all answers in ONE message

    run_tool(name, args):  unknown tool? -> error  |  bad input? -> error  |  crash? -> error
                           too long? -> truncated  |  otherwise -> the result

Self-check (free, fake Claude):    .venv/Scripts/python module2_tool_runner/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python module2_tool_runner/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module2_tool_runner/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from course_helpers import FUNCTIONS, SPECS, call_claude, last_text, list_files, read_file

client = None                       # filled in at the bottom: a fake, pretend or real Claude
MAX_RESULT_CHARS = 2000             # longer tool results are cut, so one big file can't flood the context
SYSTEM = "You are the file assistant of Cerro Verde Coffee. Use the tools to answer. Keep answers short."
# -----------------------------------------------------------------------------


def search_files(text):
    hits = []
    for path in list_files().splitlines():
        for line in read_file(path).splitlines():
            if text.lower() in line.lower():
                hits.append(f"{path}: {line.strip()}")
    return "\n".join(hits) if hits else f"No matches for {text!r}"


SEARCH_SPEC = {
    "name": "search_files",
    "description": "Find every line in the workspace files that contains some text (case-insensitive).",
    "input_schema": {"type": "object", "properties": {
        "text": {"type": "string", "description": "The text to look for"}}, "required": ["text"]},
}

REGISTRY = {name: {"spec": SPECS[name], "fn": FUNCTIONS[name]} for name in ("list_files", "read_file", "count_words")}
REGISTRY["search_files"] = {"spec": SEARCH_SPEC, "fn": search_files}


def tool_specs():
    """What we send to Claude: the spec of every registered tool (done for you)."""
    return [entry["spec"] for entry in REGISTRY.values()]


def validate(spec, args):
    schema = spec["input_schema"]
    for key in schema.get("required", []):
        if key not in args:
            return f"Missing required input '{key}'"
    checks = {"string": lambda v: isinstance(v, str),
              "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
              "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
              "boolean": lambda v: isinstance(v, bool)}
    for key, value in args.items():
        wanted = schema.get("properties", {}).get(key, {}).get("type")
        if wanted in checks and not checks[wanted](value):
            return f"Input '{key}' must be of type {wanted}, got {type(value).__name__}"
    return None


def run_tool(name, args):
    if name not in REGISTRY:
        return f"Unknown tool '{name}'. Available tools: {', '.join(REGISTRY)}", True
    problem = validate(REGISTRY[name]["spec"], args)
    if problem:
        return problem, True
    try:
        result = str(REGISTRY[name]["fn"](**args))
    except Exception as e:
        return f"{type(e).__name__}: {e}", True
    if len(result) > MAX_RESULT_CHARS:
        result = result[:MAX_RESULT_CHARS] + f"\n[truncated: showing {MAX_RESULT_CHARS} of {len(result)} characters]"
    return result, False


class State(TypedDict):
    messages: Annotated[list, operator.add]


def agent(state: State) -> dict:
    """Done for you (Module 1, without the budget to keep it short)."""
    response = call_claude(client, state["messages"], system=SYSTEM, tools=tool_specs())
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


def tools(state: State) -> dict:
    results = []
    for block in state["messages"][-1]["content"]:
        if block["type"] != "tool_use":
            continue
        content, is_error = run_tool(block["name"], block["input"])
        result = {"type": "tool_result", "tool_use_id": block["id"], "content": content}
        if is_error:
            result["is_error"] = True
        results.append(result)
    return {"messages": [{"role": "user", "content": results}]}


def route(state: State) -> str:
    return "tools" if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]) else END


def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route, ["tools", END])
    builder.add_edge("tools", "agent")
    return builder.compile()


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, scratch_workspace, write_file
    scratch_workspace()

    def reference_search(text):
        hits = [f"{p}: {l.strip()}" for p in list_files().splitlines() for l in read_file(p).splitlines()
                if text.lower() in l.lower()]
        return "\n".join(hits) if hits else f"No matches for {text!r}"

    try:
        got = [search_files("LATTE"), search_files("pizza")]
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    want = [reference_search("LATTE"), "No matches for 'pizza'"]
    if got != want:
        print(f"[FAIL] TODO 1: search_files('LATTE') expected:\n{want[0]}\n       got:\n{got[0]}")
        if got[1] != want[1]:
            print(f"       search_files('pizza') expected {want[1]!r}, got {got[1]!r}")
        return
    print("[PASS] TODO 1: search_files finds 'latte' in 3 files and says when nothing matches")

    schema = SEARCH_SPEC.get("input_schema", {})
    if not (SEARCH_SPEC.get("name") == "search_files" and SEARCH_SPEC.get("description")
            and schema.get("properties", {}).get("text", {}).get("type") == "string" and schema.get("required") == ["text"]):
        print("[FAIL] TODO 2: SEARCH_SPEC needs name 'search_files', a description and a required string 'text'")
        return
    print("[PASS] TODO 2: search_files described for Claude")

    names = ["list_files", "read_file", "count_words", "search_files"]
    ok = sorted(REGISTRY) == sorted(names) and all(
        isinstance(REGISTRY[n], dict) and REGISTRY[n].get("spec", {}).get("name") == n and callable(REGISTRY[n].get("fn"))
        for n in REGISTRY)
    if not ok:
        print(f"[FAIL] TODO 3: REGISTRY needs exactly {names}, each {{'spec': ..., 'fn': ...}}; got keys {list(REGISTRY)}")
        return
    print("[PASS] TODO 3: the registry has 4 tools, each with a spec and a function")

    cases = [
        (SPECS["read_file"], {"path": "menu.md"}, None),
        (SPECS["read_file"], {}, "Missing required input 'path'"),
        (SPECS["read_file"], {"path": 42}, "Input 'path' must be of type string, got int"),
        ({"input_schema": {"properties": {"n": {"type": "integer"}}, "required": ["n"]}}, {"n": True},
         "Input 'n' must be of type integer, got bool"),
        ({"input_schema": {"properties": {"x": {"type": "number"}}, "required": []}}, {"x": 2.5}, None),
    ]
    for spec, args, want in cases:
        try:
            got = validate(spec, args)
        except Exception as e:
            print(f"[FAIL] TODO 4: validate(..., {args}) crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 4: validate(..., {args}) expected {want!r}, got {got!r}")
            return
    print("[PASS] TODO 4: validate catches missing inputs and wrong types (a bool is not an integer)")

    write_file("big.txt", "coffee " * 1000)
    cases = [
        (("count_words", {"path": "todo.md"}), (f"todo.md has {len(read_file('todo.md').split())} words", False)),
        (("fly", {}), ("Unknown tool 'fly'. Available tools: " + ", ".join(REGISTRY), True)),
        (("read_file", {}), ("Missing required input 'path'", True)),
    ]
    for (name, args), want in cases:
        try:
            got = run_tool(name, args)
        except Exception as e:
            print(f"[FAIL] TODO 5: run_tool({name!r}, {args}) raised {type(e).__name__}: {e} (it must never raise)")
            return
        if tuple(got) != want:
            print(f"[FAIL] TODO 5: run_tool({name!r}, {args}) expected {want!r}\n       got {got!r}")
            return
    try:
        missing = run_tool("read_file", {"path": "nope.md"})
        big = run_tool("read_file", {"path": "big.txt"})
    except Exception as e:
        print(f"[FAIL] TODO 5: run_tool raised {type(e).__name__}: {e} (catch exceptions and return them)")
        return
    if not (missing[1] is True and str(missing[0]).startswith("FileNotFoundError:")):
        print(f"[FAIL] TODO 5: a missing file should give ('FileNotFoundError: ...', True), got {missing!r}")
        return
    want_big = "coffee " * 1000
    want_big = want_big[:MAX_RESULT_CHARS] + f"\n[truncated: showing {MAX_RESULT_CHARS} of {len(want_big)} characters]"
    if tuple(big) != (want_big, False):
        print(f"[FAIL] TODO 5: a 7000-character file should be cut to {MAX_RESULT_CHARS} characters + the truncated note")
        print(f"       the end of your result: {str(big[0])[-70:]!r}")
        return
    print("[PASS] TODO 5: run_tool turns unknown tools, bad input and crashes into errors, and truncates long results")

    try:
        client = fake = FakeClaude([
            fake_tool_calls(("toolu_1", "read_file", {"path": "todo.md"}), ("toolu_2", "fly", {}),
                            ("toolu_3", "count_words", {"path": "todo.md"})),
            fake_text("Done."),
        ])
        build_graph().invoke({"messages": [{"role": "user", "content": "Read and count todo.md"}]})
    except Exception as e:
        print(f"[FAIL] TODO 6: three tool calls in one message crashed the graph: {type(e).__name__}: {e}")
        return
    sent = fake.requests[1]["messages"][-1] if len(fake.requests) > 1 else {}
    want = {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "toolu_1", "content": read_file("todo.md")},
        {"type": "tool_result", "tool_use_id": "toolu_2", "is_error": True,
         "content": "Unknown tool 'fly'. Available tools: " + ", ".join(REGISTRY)},
        {"type": "tool_result", "tool_use_id": "toolu_3", "content": f"todo.md has {len(read_file('todo.md').split())} words"}]}
    if sent != want:
        print(f"[FAIL] TODO 6: expected ONE user message with 3 tool_results in order:\n       {want}\n       got:\n       {sent}")
        return
    print("[PASS] TODO 6: three parallel tool calls -> three results in one message, the bad one marked is_error")
    print("\nModule 2 complete! Try it for free:  .\\.venv\\Scripts\\python module2_tool_runner\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendHarnessClaude, real_client
    if pretend:
        client = PretendHarnessClaude()
        print("Using the PRETEND Claude: free and rule-based.")
    else:
        client = real_client()
    graph = build_graph()
    print("Try: 'read menu.md and nope.md', 'search for \"latte\"', 'count the words in todo.md'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        state = graph.invoke({"messages": [{"role": "user", "content": text}]})
        for block in state["messages"][-2]["content"] if len(state["messages"]) > 2 else []:
            if isinstance(block, dict) and block.get("type") == "tool_result":
                flag = "error" if block.get("is_error") else "ok"
                print(f"   [{flag}] {str(block['content'])[:90]!r}")
        print(f"Claude: {last_text(state)}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
