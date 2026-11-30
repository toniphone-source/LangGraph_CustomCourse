"""
Module 3: Permissions and hooks
    START --> agent <--> tools --> (every tool call goes through the guard below)

    tool call --> pre-hooks --> permission rules --> deny  -> error result
                  (can block)   (deny, then allow)   ask   -> interrupt(): you answer y/n
                                                     allow -> run_tool() --> post-hooks --> result
                  ...and every decision is written to state["audit"]

Self-check (free, fake Claude):    .venv/Scripts/python module3_permissions_hooks/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python module3_permissions_hooks/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module3_permissions_hooks/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import fnmatch
import operator
import re
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, interrupt
from course_helpers import call_claude, last_text
from harness_library import describe, run_tool, tool_specs   # Module 2, ready-made (6 tools now)

client = None                       # filled in at the bottom: a fake, pretend or real Claude
SYSTEM = "You are the file assistant of Cerro Verde Coffee. Use the tools to answer. Keep answers short."

# The rules, Claude Code style: "tool" matches every call of that tool, "tool(pattern)" only calls whose
# "path" matches the pattern. Deny rules win over allow rules; a call no rule matches -> ask the user.
PERMISSIONS = {
    "deny": ["delete_file", "read_file(secrets/*)"],
    "allow": ["list_files", "read_file", "count_words", "search_files", "write_file(notes/*)"],
}
# -----------------------------------------------------------------------------


# TODO 1: rule_matches(rule, name, args) -> True/False
#   - a plain rule like "read_file" matches when rule == name
#   - a rule with a pattern like "read_file(secrets/*)" matches when the tool name is the part before "("
#     AND fnmatch.fnmatch(args.get("path", ""), <the part between the brackets>)
#   HINT: re.fullmatch(r"(\w+)\((.*)\)", rule) gives you both parts (or None for a plain rule)
#   EXAMPLE
#     rule_matches("read_file", "read_file", {"path": "menu.md"})                    -> True
#     rule_matches("read_file(secrets/*)", "read_file", {"path": "secrets/a.txt"})   -> True
#     rule_matches("read_file(secrets/*)", "read_file", {"path": "menu.md"})         -> False
#     rule_matches("write_file(notes/*)", "read_file", {"path": "notes/a.md"})       -> False  (other tool)
def rule_matches(rule, name, args):
    pass


# TODO 2: decide(name, args) -> "deny", "allow" or "ask"
#   1. any rule in PERMISSIONS["deny"] matches  -> "deny"   (deny always wins)
#   2. any rule in PERMISSIONS["allow"] matches -> "allow"
#   3. nothing matches                          -> "ask"
#   EXAMPLE
#     decide("read_file", {"path": "menu.md"})              -> "allow"
#     decide("read_file", {"path": "secrets/api_keys.txt"}) -> "deny"
#     decide("write_file", {"path": "notes/idea.md", ...})  -> "allow"
#     decide("write_file", {"path": "menu.md", ...})        -> "ask"
def decide(name, args):
    pass


# TODO 3: a PRE-hook. stay_in_workspace(name, args) -> None (fine) or {"block": "Paths must stay inside the workspace"}
#   Block when args.get("path", "") goes outside the workspace:
#     - one of its parts is ".."   (split on "/" and "\": re.split(r"[\\/]", path))
#     - it starts with "/" or "\"  (an absolute path)
#     - it starts with a drive letter like "C:"   (re.match(r"^[A-Za-z]:", path))
#   EXAMPLE
#     stay_in_workspace("read_file", {"path": "notes/ideas.md"})       -> None
#     stay_in_workspace("read_file", {"path": "../course_helpers.py"}) -> {"block": "Paths must stay inside the workspace"}
#     stay_in_workspace("list_files", {})                              -> None
def stay_in_workspace(name, args):
    pass


# TODO 4: a POST-hook. redact_secrets(name, args, result) -> the result with every API key replaced
#   An API key here looks like "sk-" followed by letters, digits and dashes: re.sub(r"sk-[A-Za-z0-9-]+", "[REDACTED]", result)
#   EXAMPLE
#     redact_secrets("search_files", {"text": "key"}, "payments_key = sk-live-4f9a2c")  -> "payments_key = [REDACTED]"
def redact_secrets(name, args, result):
    pass


PRE_HOOKS = [stay_in_workspace]     # run before every tool call
POST_HOOKS = [redact_secrets]       # run on every tool result


class State(TypedDict):
    messages: Annotated[list, operator.add]
    audit: Annotated[list, operator.add]          # one line per tool call: what was decided


def agent(state: State) -> dict:
    """Done for you."""
    response = call_claude(client, state["messages"], system=SYSTEM, tools=tool_specs())
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


# TODO 5: tools, the guard. Three phases, in this order (interrupt re-runs this node from the top, so
#   NOTHING with a side effect may happen before the interrupt):
#   Phase 1 - decide, for every tool_use block (name = block["name"], args = block["input"]):
#       the first PRE_HOOKS hook that returns something -> verdict "blocked" (keep its "block" reason)
#       otherwise verdict = decide(name, args)
#   Phase 2 - ask: if any verdict is "ask", call interrupt ONCE:
#       answer = interrupt({"question": "Allow these tool calls? (y/n)", "calls": [describe(name, args) for each ask]})
#       approved = answer.strip().lower() in ("y", "yes")
#   Phase 3 - act, for every call in order, building a tool_result and an audit line:
#       blocked           -> is_error, content f"Blocked by hook: {reason}",                   audit "blocked: ..."
#       deny              -> is_error, content f"Permission denied: {name} is not allowed here", audit "deny: ..."
#       ask, not approved -> is_error, content f"The user declined {name}",                    audit "declined: ..."
#       allow             -> content, is_error = run_tool(name, args); every POST_HOOKS hook:
#                            content = hook(name, args, content);                              audit "allow: ..."
#       ask + approved    -> the same as allow,                                                audit "approved: ..."
#       (the audit line is f"{label}: {describe(name, args)}", e.g. "deny: delete_file(path='todo.md')")
#   Return {"messages": [ <one user message with all results> ], "audit": [ <the audit lines> ]}
#   EXAMPLE
#     last message asks: read_file(menu.md), read_file(secrets/api_keys.txt), read_file(../course_helpers.py)
#     returns: results  "# Cerro Verde ..." | "Permission denied: read_file is not allowed here" (is_error)
#                       | "Blocked by hook: Paths must stay inside the workspace" (is_error)
#              audit    ["allow: read_file(path='menu.md')", "deny: read_file(path='secrets/api_keys.txt')",
#                        "blocked: read_file(path='../course_helpers.py')"]
def tools(state: State) -> dict:
    pass


def route(state: State) -> str:
    return "tools" if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]) else END


def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route, ["tools", END])
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())   # interrupt() needs a checkpointer


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    import harness_library as ref
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, read_file, scratch_workspace
    scratch_workspace()

    cases = [("read_file", "read_file", {"path": "menu.md"}, True),
             ("read_file(secrets/*)", "read_file", {"path": "secrets/a.txt"}, True),
             ("read_file(secrets/*)", "read_file", {"path": "menu.md"}, False),
             ("write_file(notes/*)", "read_file", {"path": "notes/a.md"}, False),
             ("list_files", "read_file", {"path": "menu.md"}, False)]
    for rule, name, args, want in cases:
        try:
            got = rule_matches(rule, name, args)
        except Exception as e:
            print(f"[FAIL] TODO 1: rule_matches({rule!r}, {name!r}, {args}) crashed: {type(e).__name__}: {e}")
            return
        if bool(got) != want or got is None:
            print(f"[FAIL] TODO 1: rule_matches({rule!r}, {name!r}, {args}) should be {want}, got {got}")
            return
    print("[PASS] TODO 1: rule_matches understands 'tool' and 'tool(pattern)' rules")

    cases = [("read_file", {"path": "menu.md"}, "allow"), ("read_file", {"path": "secrets/api_keys.txt"}, "deny"),
             ("write_file", {"path": "notes/idea.md", "content": "x"}, "allow"),
             ("write_file", {"path": "menu.md", "content": "x"}, "ask"), ("delete_file", {"path": "notes/a.md"}, "deny"),
             ("fly", {}, "ask")]
    for name, args, want in cases:
        try:
            got = decide(name, args)
        except Exception as e:
            print(f"[FAIL] TODO 2: decide({name!r}, {args}) crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 2: decide({name!r}, {args}) should be {want!r}, got {got!r}")
            return
    print("[PASS] TODO 2: decide -> deny beats allow, and anything unknown is 'ask'")

    block = {"block": "Paths must stay inside the workspace"}
    cases = [({"path": "notes/ideas.md"}, None), ({"path": "../course_helpers.py"}, block),
             ({"path": "notes\\..\\..\\x.md"}, block), ({"path": "C:/Windows/win.ini"}, block),
             ({"path": "/etc/passwd"}, block), ({}, None), ({"path": "my..notes.md"}, None)]
    for args, want in cases:
        try:
            got = stay_in_workspace("read_file", args)
        except Exception as e:
            print(f"[FAIL] TODO 3: stay_in_workspace('read_file', {args}) crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 3: stay_in_workspace('read_file', {args}) should be {want}, got {got}")
            return
    print("[PASS] TODO 3: stay_in_workspace blocks '..', absolute paths and drive letters")

    try:
        got = redact_secrets("search_files", {}, "payments_key = sk-live-4f9a2c\nbackup = sk-test-0a1b")
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    if got != "payments_key = [REDACTED]\nbackup = [REDACTED]":
        print(f"[FAIL] TODO 4: expected 'payments_key = [REDACTED]\\nbackup = [REDACTED]', got {got!r}")
        return
    print("[PASS] TODO 4: redact_secrets hides API keys")

    graph = build_graph()

    def run(thread, script, text):
        global client
        client = fake = FakeClaude(script)
        config = {"configurable": {"thread_id": thread}}
        result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
        return result, fake, config

    try:
        result, fake, config = run("a", [
            fake_tool_calls(("t1", "read_file", {"path": "menu.md"}), ("t2", "read_file", {"path": "secrets/api_keys.txt"}),
                            ("t3", "read_file", {"path": "../course_helpers.py"}), ("t4", "search_files", {"text": "key"})),
            fake_text("Here is what I found.")], "Show me everything")
    except Exception as e:
        print(f"[FAIL] TODO 5: the guard crashed: {type(e).__name__}: {e}")
        return
    sent = fake.requests[1]["messages"][-1]["content"] if len(fake.requests) > 1 else None
    want = [{"type": "tool_result", "tool_use_id": "t1", "content": read_file("menu.md")},
            {"type": "tool_result", "tool_use_id": "t2", "is_error": True,
             "content": "Permission denied: read_file is not allowed here"},
            {"type": "tool_result", "tool_use_id": "t3", "is_error": True,
             "content": "Blocked by hook: Paths must stay inside the workspace"},
            {"type": "tool_result", "tool_use_id": "t4", "content": ref.redact_secrets("", {}, ref.search_files("key"))}]
    if sent != want:
        print("[FAIL] TODO 5: for allow / deny / blocked / post-hook calls, expected:")
        for w in want:
            print(f"         {w}")
        print(f"       got:\n         {sent}")
        return
    want_audit = ["allow: read_file(path='menu.md')", "deny: read_file(path='secrets/api_keys.txt')",
                  "blocked: read_file(path='../course_helpers.py')", "allow: search_files(text='key')"]
    if result.get("audit") != want_audit:
        print(f"[FAIL] TODO 5: audit should be {want_audit}\n       got {result.get('audit')}")
        return
    print("[PASS] TODO 5: allow, deny, blocked and redacted results, plus the audit log")

    before = read_file("todo.md")
    try:
        result, fake, config = run("b", [fake_tool_calls(("t5", "write_file", {"path": "todo.md", "content": "1. Rest\n"})),
                                         fake_text("Done.")], "Replace my to-do list")
    except Exception as e:
        print(f"[FAIL] TODO 5: an 'ask' call crashed: {type(e).__name__}: {e}")
        return
    pending = result.get("__interrupt__")
    if not pending:
        print("[FAIL] TODO 5: write_file(todo.md) matches no rule, so the graph must pause with interrupt()")
        return
    if read_file("todo.md") != before:
        print("[FAIL] TODO 5: the file was written BEFORE you approved it. Do the interrupt before running any tool.")
        return
    value = pending[0].value
    if value != {"question": "Allow these tool calls? (y/n)", "calls": ["write_file(path='todo.md', content='1. Rest\\n')"]}:
        print(f"[FAIL] TODO 5: interrupt value should list the call to approve, got {value}")
        return
    try:
        result = graph.invoke(Command(resume="n"), config)
    except Exception as e:
        print(f"[FAIL] TODO 5: resuming with 'n' crashed: {type(e).__name__}: {e}")
        return
    if read_file("todo.md") != before or result.get("audit", [])[-1:] != ["declined: write_file(path='todo.md', content='1. Rest\\n')"]:
        print(f"[FAIL] TODO 5: answering 'n' must not write the file and must log 'declined: ...'; audit {result.get('audit')}")
        return
    print("[PASS] TODO 5: an unknown call pauses for approval; 'n' -> declined, nothing written")
    try:
        result, fake, config = run("c", [fake_tool_calls(("t6", "write_file", {"path": "todo.md", "content": "1. Rest\n"})),
                                         fake_text("Done.")], "Replace my to-do list")
        result = graph.invoke(Command(resume="y"), config)
    except Exception as e:
        print(f"[FAIL] TODO 5: resuming with 'y' crashed: {type(e).__name__}: {e}")
        return
    if read_file("todo.md") != "1. Rest\n" or result.get("audit") != ["approved: write_file(path='todo.md', content='1. Rest\\n')"]:
        print(f"[FAIL] TODO 5: answering 'y' should write the file once and log 'approved: ...'; audit {result.get('audit')}")
        return
    print("[PASS] TODO 5: 'y' -> the call runs (once) and is logged as approved")
    print("\nModule 3 complete! Try the guard for free:  .\\.venv\\Scripts\\python module3_permissions_hooks\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendHarnessClaude, real_client
    if pretend:
        client = PretendHarnessClaude()
        print("Using the PRETEND Claude: free and rule-based.")
    else:
        client = real_client()
    graph = build_graph()
    config = {"configurable": {"thread_id": "live-guard"}}
    print("Try: 'read secrets/api_keys.txt', 'read ../course_helpers.py', 'write notes/plan.md \"open at 8\"',\n"
          "     'write todo.md \"rest\"', 'delete todo.md', 'search for \"key\"'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        seen = len(graph.get_state(config).values.get("audit", []))
        result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
        while "__interrupt__" in result:
            value = result["__interrupt__"][0].value
            print(f"   {value['question']}")
            for call in value["calls"]:
                print(f"     - {call}")
            result = graph.invoke(Command(resume=input("   Your answer: ")), config)
        for line in result.get("audit", [])[seen:]:
            print(f"   [audit] {line}")
        print(f"Claude: {last_text(result)}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
