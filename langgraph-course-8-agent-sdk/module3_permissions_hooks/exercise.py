"""
Module 3: Permissions and hooks
    Claude asks for a tool. Claude Code checks it in this order (the same idea as your Course 6 guard):

      1. PreToolUse hooks        your protect_secrets()  -> can deny ANY call, even an allowed one
      2. deny rules              disallowed_tools
      3. permission mode         "default" here: no automatic approvals
      4. allow rules             allowed_tools           -> approved, no question asked
      5. can_use_tool callback   your approve()          -> allow / deny, or ask the user
      ... the tool runs ...
      PostToolUse hooks          your audit()            -> sees the input and the result

Self-check (free, pretend Claude Code):  .venv/Scripts/python module3_permissions_hooks/exercise.py
Chat (free, pretend Claude Code):       .venv/Scripts/python module3_permissions_hooks/exercise.py fake
Live (real Claude Code, costs money):   .venv/Scripts/python module3_permissions_hooks/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import asyncio
import json
from claude_agent_sdk import ClaudeAgentOptions, HookMatcher, PermissionResultAllow, PermissionResultDeny
from course_helpers import MODEL, WORKSPACE, PretendClaudeCode, announce, show
from sdk_library import ORDERS, SHOP, SYSTEM, collect, inside, summarize   # Modules 1-2, ready-made

AUDIT = []                           # audit() adds one line per tool that ran
ASK = input                          # how approve() asks the user (the self-check replaces it)
# -----------------------------------------------------------------------------


# TODO 1: the can_use_tool callback. Claude Code calls it for every tool call that no earlier step decided.
#   async def approve(tool_name, input_data, context) -> PermissionResultAllow() or PermissionResultDeny(message=...)
#   - "Write": inside("notes", input_data.get("file_path", "")) -> allow without asking;
#              otherwise deny, message "I may only write files inside notes/"
#   - "mcp__shop__place_order" with input_data.get("quantity", 0) > 5 -> deny, message "Orders of more than 5 items need a manager"
#   - anything else: answer = ASK(f"Allow {tool_name} {json.dumps(input_data)}? (y/n) ")
#       "y" or "yes" (any case, spaces ignored) -> allow;  else deny, message "The user said no"
#   The message is what Claude reads, so it can explain or try something else.
async def approve(tool_name, input_data, context):
    pass


# TODO 2: a PreToolUse hook. async def protect_secrets(input_data, tool_use_id, context) -> dict
#   input_data["tool_name"] and input_data["tool_input"] tell you the call.
#   target = the text of tool_input's "file_path", "path", "pattern" and "command" (whichever exist), joined with spaces
#   - "secrets" in target                                      -> deny("secrets/ is off limits")
#   - a Bash call whose command (stripped) starts with "rm "   -> deny("Deleting files is not allowed")
#   - otherwise -> {}   (an empty dict: no opinion, the normal checks continue)
#   deny(reason) is the dict Claude Code expects (write it as a small helper):
#     {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
#                             "permissionDecisionReason": reason}}
def deny(reason):
    pass


async def protect_secrets(input_data, tool_use_id, context):
    pass


# TODO 3: a PostToolUse hook. async def audit(input_data, tool_use_id, context) -> {}
#   AUDIT.append(f"{input_data['tool_name']} {json.dumps(input_data['tool_input'])}") and return {}
async def audit(input_data, tool_use_id, context):
    pass


# TODO 4: make_options() -> ClaudeAgentOptions with
#   cwd=str(WORKSPACE), system_prompt=SYSTEM, model=MODEL, max_turns=8, permission_mode="default",
#   tools=["Read", "Write", "Glob", "Grep", "Bash"], mcp_servers={"shop": SHOP},
#   allowed_tools=["Read", "Glob", "Grep", "mcp__shop__get_price"]     (place_order and Write are NOT here: they ask)
#   can_use_tool=approve,
#   hooks={"PreToolUse": [HookMatcher(hooks=[protect_secrets])],     no matcher = every tool
#          "PostToolUse": [HookMatcher(hooks=[audit])]}
def make_options():
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
async def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    import warnings
    from claude_agent_sdk import CanUseToolShadowedWarning
    from course_helpers import Nok, arun_todo_tests, crash_line, expect, ready_made, solution
    warnings.filterwarnings("ignore", category=CanUseToolShadowedWarning)
    sol = solution("module3_permissions_hooks")

    async def todo1():
        asked = []
        tests = [("Write", {"file_path": "notes/plan.md", "content": "x"}, "allow", None),
                 ("Write", {"file_path": str(WORKSPACE / "notes" / "a.md"), "content": "x"}, "allow", None),
                 ("Write", {"file_path": "menu.md", "content": "x"}, "deny", "I may only write files inside notes/"),
                 ("Write", {"file_path": "notes/../menu.md", "content": "x"}, "deny", "I may only write files inside notes/"),
                 ("mcp__shop__place_order", {"product": "latte", "quantity": 9}, "deny", "Orders of more than 5 items need a manager"),
                 ("mcp__shop__place_order", {"product": "latte", "quantity": 2}, "allow", None)]
        with ready_made(globals(), ASK=lambda q: asked.append(q) or "y"):
            for name, args, want, message in tests:
                try:
                    got = await approve(name, args, None)
                except Exception as e:
                    raise Nok(f"approve({name!r}, {args}) crashed: {type(e).__name__}: {e}{crash_line(e)}")
                kind = "allow" if isinstance(got, PermissionResultAllow) else "deny" if isinstance(got, PermissionResultDeny) else None
                expect(kind == want and (not message or got.message == message),
                       f"approve({name!r}, {args}) should {want}" + (f" with {message!r}" if message else "") + f"; got {got}")
        expect(len(asked) == 1 and "mcp__shop__place_order" in asked[0],
               f"only the 2-latte order should ASK the user; asked {len(asked)} time(s)")
        with ready_made(globals(), ASK=lambda q: "no"):
            got = await approve("Bash", {"command": "ls"}, None)
        expect(isinstance(got, PermissionResultDeny) and got.message == "The user said no",
               f"answering 'no' should deny with 'The user said no', got {got}")
        return "approve allows notes/ writes, denies big orders and other writes, and asks about the rest"

    async def todo2():
        def hook_in(name, tool_input):
            return {"hook_event_name": "PreToolUse", "tool_name": name, "tool_input": tool_input, "session_id": "s", "cwd": "."}
        tests = [("Read", {"file_path": "secrets/api_keys.txt"}, "secrets/ is off limits"),
                 ("Grep", {"pattern": "key", "path": "secrets"}, "secrets/ is off limits"),
                 ("Bash", {"command": "  rm menu.md"}, "Deleting files is not allowed"),
                 ("Bash", {"command": "ls"}, None), ("Read", {"file_path": "menu.md"}, None)]
        for name, tool_input, reason in tests:
            got = await protect_secrets(hook_in(name, tool_input), "t1", None)
            want = {} if reason is None else {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                                      "permissionDecisionReason": reason}}
            expect(got == want, f"protect_secrets({name}, {tool_input}) should return {want}\n       got {got}")
        return "protect_secrets denies secrets/ and rm, and has no opinion about the rest"

    async def todo3():
        AUDIT.clear()
        got = await audit({"tool_name": "Read", "tool_input": {"file_path": "menu.md"}, "tool_response": "..."}, "t1", None)
        expect(got == {} and AUDIT == ['Read {"file_path": "menu.md"}'],
               f"audit should add 'Read {{\"file_path\": \"menu.md\"}}' and return {{}}; it returned {got} and AUDIT = {AUDIT}")
        return "audit logs every tool that ran"

    async def todo4():
        with ready_made(globals(), approve=sol.approve, protect_secrets=sol.protect_secrets, audit=sol.audit):
            options = make_options()
        expect(isinstance(options, ClaudeAgentOptions) and options.can_use_tool is sol.approve
               and sorted(options.hooks or {}) == ["PostToolUse", "PreToolUse"]
               and "mcp__shop__place_order" not in (options.allowed_tools or []),
               "check can_use_tool=approve, both hooks, and that place_order is NOT in allowed_tools")
        sol.AUDIT.clear()
        ORDERS.clear()
        sol.ASK = lambda q: "y"
        runs = [("Read secrets/api_keys.txt", "Blocked by hook: secrets/ is off limits"),
                ("Order 9 lattes", "Orders of more than 5 items need a manager"),
                ("Order 2 lattes", "Order #"),
                ("delete menu.md", "Blocked by hook: Deleting files is not allowed")]
        for prompt, want in runs:
            s = summarize(await collect(prompt, options, PretendClaudeCode(options)))
            expect(want in (s["answer"] or ""), f"{prompt!r} should end with {want!r} in the answer, got {s['answer']!r}")
        expect(ORDERS == [("latte", 2)] and (WORKSPACE / "menu.md").exists(),
               f"only the 2-latte order should go through, and menu.md must survive; ORDERS {ORDERS}")
        expect(sol.AUDIT == ['mcp__shop__place_order {"product": "latte", "quantity": 2}'],
               f"only the tool that RAN should be audited, got {sol.AUDIT}")
        return "Read is allowed but the hook still blocks secrets/; a big order is denied; a small one asks and runs"

    await arun_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4)],
                          "Module 3 complete! Chat for free:  .\\.venv\\Scripts\\python module3_permissions_hooks\\exercise.py fake",
                          ".\\.venv\\Scripts\\python module3_permissions_hooks\\exercise.py")


async def chat(pretend=True):
    options = make_options()
    announce(pretend)
    print("Try: 'read secrets/api_keys.txt', 'order 9 lattes', 'order 2 lattes', 'delete menu.md',\n"
          "     'write notes/plan.md \"open at 8\"', 'write menu.md \"free coffee\"'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        seen = len(AUDIT)
        messages = await collect(text, options, PretendClaudeCode(options) if pretend else None)
        for m in messages:
            show(m)
        for line in AUDIT[seen:]:
            print(f"   [audit] {line}")
        print(f"Answer: {summarize(messages)['answer']}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        asyncio.run(chat(pretend=False))
    elif "fake" in sys.argv[1:]:
        asyncio.run(chat(pretend=True))
    else:
        asyncio.run(check())
