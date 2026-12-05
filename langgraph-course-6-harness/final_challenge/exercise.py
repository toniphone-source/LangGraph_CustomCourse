"""
Final challenge: your own mini Claude Code
    START --> compact --> agent --(tool_use, steps < MAX_STEPS)--> tools (guard: hooks + permissions + approval)
                            |  ^                                     |
                            |  +-------------------------------------+
                            +--(tool_use, steps = MAX_STEPS)--> budget --> END
                            +--(no tool_use)--> END

Everything from Modules 1-4 is ready-made in harness_library.py. You add one new tool, your own
permission rules and a new hook, and you assemble the harness.

Self-check (free, fake Claude):    .venv/Scripts/python final_challenge/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python final_challenge/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python final_challenge/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from course_helpers import call_claude, last_text, read_file, write_file
from harness_library import (REGISTRY, budget_results, compact, cost_dollars, guarded_tools, redact_secrets,
                             stay_in_workspace, stop_label, tool_specs, wants_tools)

client = None                       # filled in at the bottom: a fake, pretend or real Claude
MAX_STEPS = 6                       # Claude calls per question
TOKEN_LIMIT = 1200                  # compact the history when it grows past this
MAX_WRITE = 2000                    # characters one write may add
SYSTEM = ("You are the file assistant of Cerro Verde Coffee. You work ONLY inside the workspace folder. "
          "Read a file before you change it, prefer replace_in_file for small edits, and keep answers short.")
# -----------------------------------------------------------------------------


# TODO 1: a new tool, like Claude Code's Edit. replace_in_file(path, old, new):
#   text = read_file(path); count how often `old` appears in it.
#   - not exactly once -> raise ValueError(f"'old' must appear exactly once in {path}, found it {n} times")
#     (run_tool turns the exception into an error result, so Claude can retry with a longer `old`)
#   - exactly once -> write_file(path, text.replace(old, new)) and return f"Replaced 1 occurrence in {path}"
#   EXAMPLE
#     replace_in_file("notes/ideas.md", "Saturday", "Sunday")  -> "Replaced 1 occurrence in notes/ideas.md"
#     replace_in_file("menu.md", "pizza", "pasta")             -> ValueError: 'old' must appear exactly once in menu.md, found it 0 times
def replace_in_file(path, old, new):
    text = read_file(path)
    n=text.count(old)
    if n==1:
        write_file(path, text.replace(old, new))
        return f"Replaced 1 occurrence in {path}"
    raise ValueError(f"'old' must appear exactly once in {path}, found it {n} times")

# TODO 2: describe it for Claude (name "replace_in_file"; required string inputs "path", "old", "new"),
#   then make MY_REGISTRY: a copy of REGISTRY plus your tool ({"spec": REPLACE_SPEC, "fn": replace_in_file})
#   HINT: MY_REGISTRY = dict(REGISTRY), then add one key



REPLACE_SPEC = {
    "name": "replace_in_file",
    "description": ("replace a particular string from a particular file if it only appears once"),
     "input_schema": {"type": "object", "properties": {
        "path": {"type": "string"}, 
        "old": {"type": "string", "description": "The exact text to replace"},
        "new": {"type": "string", "description": "The text to put there instead"}},
        "required": ["path", "old", "new"]},
}

MY_REGISTRY = dict(REGISTRY)
MY_REGISTRY["replace_in_file"]={"spec": REPLACE_SPEC, "fn": replace_in_file}

# TODO 3: your permission rules (same format as Module 3; no match = ask)
#   deny:  delete_file, and read_file on anything in secrets/
#   allow: list_files, read_file, count_words, search_files, and BOTH write_file and replace_in_file inside notes/
#   EXAMPLE
#     replace_in_file(notes/ideas.md) -> allow     replace_in_file(menu.md) -> ask     delete_file(...) -> deny
MY_PERMISSIONS = {"deny": ["delete_file","read_file(secrets/*)"], 
                  "allow": ["list_files", "read_file", "count_words", "search_files","write_file(notes/*)","replace_in_file(notes/*)"]}


# TODO 4: a new pre-hook. max_write_size(name, args) -> None or {"block": f"Too much text in one write (limit {MAX_WRITE} characters)"}
#   Block write_file when len(args["content"]) > MAX_WRITE, and replace_in_file when len(args["new"]) > MAX_WRITE.
#   Other tools: None. (Use args.get(...) so a missing input can't crash the hook.)
def max_write_size(name, args):
    text = args.get("content", "") if name == "write_file" else args.get("new", "") if name == "replace_in_file" else ""
    if len(str(text)) > MAX_WRITE :
        return {"block": f"Too much text in one write (limit {MAX_WRITE} characters)"}
    return None


MY_PRE_HOOKS = [stay_in_workspace, max_write_size]
MY_POST_HOOKS = [redact_secrets]


class State(TypedDict):
    messages: Annotated[list, operator.add]
    steps: int
    input_tokens: Annotated[int, operator.add]
    output_tokens: Annotated[int, operator.add]
    stop: str
    audit: Annotated[list, operator.add]
    compactions: Annotated[int, operator.add]


# TODO 5: the nodes. Each one is short because the parts are ready-made (see harness_library.py):
#   compact_node(state) -> compact(state["messages"], client, TOKEN_LIMIT)
#   agent(state)        -> like Module 1: call Claude (system=SYSTEM, tools=tool_specs(MY_REGISTRY)) and return the
#                          assistant message, steps + 1, this call's input/output tokens and stop_label(stop_reason)
#   tools(state)        -> guarded_tools(state["messages"][-1], MY_PERMISSIONS, MY_PRE_HOOKS, MY_POST_HOOKS, MY_REGISTRY)
#   budget(state)       -> {"messages": [{"role": "user", "content": budget_results(state["messages"][-1], MAX_STEPS)}],
#                           "stop": "budget"}
#   route(state)        -> "tools" / "budget" / END, the Module 1 rules (wants_tools(message) tells you about tool_use)
def compact_node(state: State) -> dict:
    return compact(state["messages"], client, TOKEN_LIMIT)


def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM, tools=tool_specs(MY_REGISTRY))
    return {
        "messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}],
        "steps": state["steps"] + 1,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "stop": stop_label(response.stop_reason),
    }


def tools(state: State) -> dict:
    return guarded_tools(state["messages"][-1], MY_PERMISSIONS, MY_PRE_HOOKS, MY_POST_HOOKS, MY_REGISTRY)


def budget(state: State) -> dict:
    return {"messages": [{"role": "user", "content": budget_results(state["messages"][-1], MAX_STEPS)}],"stop": "budget"}


def route(state: State) -> str:
    wants_tools = any(b["type"] == "tool_use" for b in state["messages"][-1]["content"])
    if not wants_tools:
        return END
    return "tools" if state["steps"] < MAX_STEPS else "budget"


# TODO 6: build_graph: the picture at the top. Nodes "compact", "agent", "tools", "budget".
#   START -> compact -> agent; conditional edges from agent with route (targets ["tools", "budget", END]);
#   tools -> agent; budget -> END. Compile WITH a checkpointer (approvals and memory need one).
def build_graph():
    builder = StateGraph(State)
    builder.add_node("compact", compact_node)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_node("budget", budget)
    builder.add_edge(START, "compact")
    builder.add_edge("compact", "agent")
    builder.add_conditional_edges("agent", route, ["tools", "budget", END])
    builder.add_edge("tools", "agent")
    builder.add_edge("budget", END)
    return builder.compile(checkpointer=InMemorySaver())


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, scratch_workspace
    from harness_library import decide, run_tool
    scratch_workspace()

    try:
        ok_msg = replace_in_file("notes/ideas.md", "Saturday", "Sunday")
    except Exception as e:
        print(f"[FAIL] TODO 1: replace_in_file('notes/ideas.md', 'Saturday', 'Sunday') crashed: {type(e).__name__}: {e}")
        return
    if ok_msg != "Replaced 1 occurrence in notes/ideas.md" or "Sunday latte-art" not in read_file("notes/ideas.md"):
        print(f"[FAIL] TODO 1: expected the file changed and 'Replaced 1 occurrence in notes/ideas.md', got {ok_msg!r}")
        return
    for old, n in (("pizza", 0), ("- ", 2)):
        try:
            replace_in_file("notes/ideas.md", old, "x")
            print(f"[FAIL] TODO 1: replacing {old!r} (found {n} times) must raise ValueError")
            return
        except ValueError as e:
            if str(e) != f"'old' must appear exactly once in notes/ideas.md, found it {n} times":
                print(f"[FAIL] TODO 1: wrong message: {e}")
                return
    print("[PASS] TODO 1: replace_in_file changes exactly one occurrence, else raises ValueError")

    spec = REPLACE_SPEC.get("input_schema", {})
    if not (REPLACE_SPEC.get("name") == "replace_in_file" and sorted(spec.get("required", [])) == ["new", "old", "path"]
            and set(MY_REGISTRY) == set(REGISTRY) | {"replace_in_file"} and MY_REGISTRY.get("replace_in_file", {}).get("fn") is replace_in_file):
        print("[FAIL] TODO 2: REPLACE_SPEC needs name 'replace_in_file' + required path/old/new, and MY_REGISTRY = REGISTRY + your tool")
        return
    if "replace_in_file" in REGISTRY:
        print("[FAIL] TODO 2: copy REGISTRY (dict(REGISTRY)) instead of changing it")
        return
    err = run_tool("replace_in_file", {"path": "menu.md", "old": "pizza", "new": "x"}, MY_REGISTRY)
    if err != ("ValueError: 'old' must appear exactly once in menu.md, found it 0 times", True):
        print(f"[FAIL] TODO 2: run_tool with your registry should give the ValueError as an error result, got {err}")
        return
    print("[PASS] TODO 2: replace_in_file is registered, and its errors reach Claude as error results")

    table = [("read_file", {"path": "menu.md"}, "allow"), ("read_file", {"path": "secrets/api_keys.txt"}, "deny"),
             ("delete_file", {"path": "notes/ideas.md"}, "deny"), ("write_file", {"path": "notes/a.md", "content": ""}, "allow"),
             ("replace_in_file", {"path": "notes/ideas.md", "old": "a", "new": "b"}, "allow"),
             ("replace_in_file", {"path": "menu.md", "old": "a", "new": "b"}, "ask"), ("search_files", {"text": "x"}, "allow"),
             ("write_file", {"path": "menu.md", "content": ""}, "ask")]
    for name, args, want in table:
        got = decide(name, args, MY_PERMISSIONS)
        if got != want:
            print(f"[FAIL] TODO 3: {name}({args.get('path', '')}) should be {want!r} with your rules, got {got!r}")
            return
    print("[PASS] TODO 3: your permission rules give the right answer for 8 kinds of calls")

    block = {"block": f"Too much text in one write (limit {MAX_WRITE} characters)"}
    cases = [("write_file", {"path": "a.md", "content": "x" * (MAX_WRITE + 1)}, block),
             ("write_file", {"path": "a.md", "content": "x" * MAX_WRITE}, None),
             ("replace_in_file", {"path": "a.md", "old": "a", "new": "y" * (MAX_WRITE + 5)}, block),
             ("read_file", {"path": "a.md"}, None), ("write_file", {"path": "a.md"}, None)]
    for name, args, want in cases:
        try:
            got = max_write_size(name, args)
        except Exception as e:
            print(f"[FAIL] TODO 4: max_write_size({name!r}, ...) crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 4: max_write_size({name!r}, ...) should be {want}, got {got}")
            return
    print("[PASS] TODO 4: max_write_size blocks writes over the limit")

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] TODO 6: the graph could not be built: {type(e).__name__}: {e}")
        return
    if graph.checkpointer is None:
        print("[FAIL] TODO 6: compile WITH a checkpointer")
        return

    def ask(thread, script, text):
        global client
        client = fake = FakeClaude(script)
        config = {"configurable": {"thread_id": thread}}
        return graph.invoke({"messages": [{"role": "user", "content": text}], "steps": 0, "stop": ""}, config), fake, config

    try:
        state, fake, config = ask("a", [
            fake_tool_calls(("t1", "replace_in_file", {"path": "notes/ideas.md", "old": "loyalty card", "new": "stamp card"}),
                            ("t2", "read_file", {"path": "secrets/api_keys.txt"})),
            fake_text("Changed it. I can't open the secrets folder.")], "Use stamp card, and show me the keys")
    except Exception as e:
        print(f"[FAIL] TODO 5/6: a normal question crashed: {type(e).__name__}: {e}")
        return
    first = fake.requests[0] if fake.requests else {}
    if first.get("system") != SYSTEM or "replace_in_file" not in [t["name"] for t in first.get("tools", [])]:
        print("[FAIL] TODO 5: agent must send system=SYSTEM and tools=tool_specs(MY_REGISTRY)")
        return
    want_audit = ["allow: replace_in_file(path='notes/ideas.md', old='loyalty card', new='stamp card')",
                  "deny: read_file(path='secrets/api_keys.txt')"]
    if state.get("audit") != want_audit or "stamp card" not in read_file("notes/ideas.md"):
        print(f"[FAIL] TODO 5: expected the edit to run and the secrets read to be denied; audit {state.get('audit')}")
        return
    if (state.get("steps"), state.get("stop")) != (2, "done"):
        print(f"[FAIL] TODO 5: expected steps 2 and stop 'done', got {state.get('steps')} and {state.get('stop')!r}")
        return
    print("[PASS] TODO 5: an allowed edit runs, a secrets read is denied, steps and stop are tracked")

    try:
        state, fake, config = ask("b", [fake_tool_calls(("t3", "replace_in_file", {"path": "menu.md", "old": "latte: 3.80",
                                                                                  "new": "latte: 3.90"})),
                                        fake_text("The latte is now 3.90.")], "Raise the latte price to 3.90")
        if "__interrupt__" not in state or "3.90" in read_file("menu.md"):
            print("[FAIL] TODO 5: editing menu.md must pause for approval BEFORE anything is written")
            return
        state = graph.invoke(Command(resume="y"), config)
    except Exception as e:
        print(f"[FAIL] TODO 5/6: an approval crashed: {type(e).__name__}: {e}")
        return
    if "latte: 3.90" not in read_file("menu.md") or not state.get("audit", [""])[-1].startswith("approved: replace_in_file"):
        print(f"[FAIL] TODO 5: after 'y' the edit should run and be logged as approved; audit {state.get('audit')}")
        return
    print("[PASS] TODO 5: editing menu.md waits for your 'y', then runs")

    try:
        state, fake, config = ask("c", [fake_tool_calls((f"t{i}", "list_files", {})) for i in range(MAX_STEPS)], "List forever")
    except RuntimeError as e:
        print(f"[FAIL] TODO 5/6: the loop didn't stop after {MAX_STEPS} Claude calls ({e})")
        return
    except Exception as e:
        print(f"[FAIL] TODO 5/6: an endless run crashed: {type(e).__name__}: {e}")
        return
    if (state.get("steps"), state.get("stop")) != (MAX_STEPS, "budget"):
        print(f"[FAIL] TODO 5: an endless run should stop with steps {MAX_STEPS} and stop 'budget', got "
              f"{state.get('steps')} and {state.get('stop')!r}")
        return
    print(f"[PASS] TODO 5: an endless run stops after {MAX_STEPS} Claude calls")

    try:
        for i in (1, 2, 3):
            write_file(f"big{i}.txt", f"Report {i}: " + "sales went up. " * 400)
        ask("d", [fake_tool_calls(*[(f"t{8 + i}", "read_file", {"path": f"big{i}.txt"}) for i in (1, 2, 3)]),
                  fake_text("Sales went up.")], "Read the three reports")
        state, fake, config = ask("d", [fake_text("SUMMARY: read big1-3.txt"), fake_text("We read three reports.")],
                                  "What did we do?")
    except Exception as e:
        print(f"[FAIL] TODO 5/6: compaction crashed: {type(e).__name__}: {e}")
        return
    if state.get("compactions") != 1 or len(state["messages"]) != 2:
        print(f"[FAIL] TODO 5/6: the second question should start with a compaction (compactions 1, 2 messages), got "
              f"{state.get('compactions')} and {len(state['messages'])}")
        return
    print("[PASS] TODO 6: a long history is compacted at the start of the next question")
    print(f"\nFinal challenge complete! Your harness: {len(MY_REGISTRY)} tools, {len(MY_PRE_HOOKS)} pre-hooks, "
          f"{len(MY_POST_HOOKS)} post-hook, a {MAX_STEPS}-step budget and compaction at ~{TOKEN_LIMIT} tokens.")
    print("Try it for free:  .\\.venv\\Scripts\\python final_challenge\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendHarnessClaude, real_client
    from harness_library import estimate_tokens
    if pretend:
        client = PretendHarnessClaude()
        print("Using the PRETEND Claude: free and rule-based.")
    else:
        client = real_client()
    graph = build_graph()
    config = {"configurable": {"thread_id": "mini-claude-code"}}
    print("Your mini Claude Code. Try: 'change \"Saturday\" to \"Sunday\" in notes/ideas.md',\n"
          "'change \"3.80\" to \"3.90\" in menu.md', 'delete todo.md', 'list the files forever'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        seen = len(graph.get_state(config).values.get("audit", []))
        state = graph.invoke({"messages": [{"role": "user", "content": text}], "steps": 0, "stop": ""}, config)
        while "__interrupt__" in state:
            value = state["__interrupt__"][0].value
            print(f"   {value['question']}")
            for call in value["calls"]:
                print(f"     - {call}")
            state = graph.invoke(Command(resume=input("   Your answer: ")), config)
        for line in state.get("audit", [])[seen:]:
            print(f"   [audit] {line}")
        print(f"Claude: {last_text(state) or '(no answer: the run stopped first)'}")
        print(f"   [stop: {state['stop']}, steps: {state['steps']}, ~{estimate_tokens(state['messages'])} tokens in context, "
              f"compactions: {state.get('compactions', 0)}, spent so far: ${cost_dollars(state):.4f}]\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
