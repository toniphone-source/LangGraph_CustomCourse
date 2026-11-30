"""
Module 1: Your first agent with query()
    query(prompt, options) ──async for──►  SystemMessage(init)
                                           AssistantMessage [ToolUseBlock Read(menu.md)]
                                           UserMessage      [ToolResultBlock "# Menu ..."]
                                           AssistantMessage [TextBlock "An espresso is $2.50."]
                                           ResultMessage    (subtype, num_turns, total_cost_usd, result)

    Claude Code runs the whole agent loop (Course 2 + Course 6) for you. You choose the options.

Self-check (free, pretend Claude Code):  .venv/Scripts/python module1_first_query/exercise.py
Chat (free, pretend Claude Code):       .venv/Scripts/python module1_first_query/exercise.py fake
Live (real Claude Code, costs money):   .venv/Scripts/python module1_first_query/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import asyncio
from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, ToolUseBlock, query
from course_helpers import MODEL, WORKSPACE, PretendClaudeCode, announce, show

SYSTEM = "You are the assistant of Cerro Verde Coffee. You can use the shop's files in your working folder. Answer briefly."
READ_ONLY = ["Read", "Glob", "Grep"]
# -----------------------------------------------------------------------------


# TODO 1: make_options() -> ClaudeAgentOptions(...) with these keyword arguments:
#   cwd=str(WORKSPACE)           the folder the agent works in (its "project")
#   system_prompt=SYSTEM
#   model=MODEL
#   tools=READ_ONLY              which built-in tools EXIST for Claude (no Write, no Bash: it can only look)
#   allowed_tools=READ_ONLY      which tools run WITHOUT asking (Module 3 is about the others)
#   max_turns=6                  a step budget, like Course 6
def make_options():
    pass


# TODO 2: collect(prompt, options, transport=None) -> a list with every message query() produces.
#   query() is an ASYNC generator: you read it with "async for", inside an "async def" function:
#       messages = []
#       async for message in query(prompt=prompt, options=options, transport=transport):
#           ...
#   (transport=None means the real Claude Code; the self-check and fake mode pass a PretendClaudeCode)
async def collect(prompt, options, transport=None):
    pass


# TODO 3: summarize(messages) -> {"tools_used": [...], "answer": ..., "turns": ..., "cost": ..., "ok": ...}
#   tools_used: the .name of every ToolUseBlock inside every AssistantMessage's .content, in order
#               (use isinstance(message, AssistantMessage) and isinstance(block, ToolUseBlock))
#   the rest comes from the ResultMessage (the last message): answer = .result, turns = .num_turns,
#               cost = .total_cost_usd (or 0.0 if it's None), ok = (.subtype == "success")
#   No ResultMessage at all -> answer None, turns 0, cost 0.0, ok False
#   EXAMPLE
#     summarize(await collect("Read menu.md", options, transport))
#       -> {"tools_used": ["Read"], "answer": "(pretend) Read: # Cerro Verde ...", "turns": 2, "cost": 0.004, "ok": True}
def summarize(messages):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
async def check():
    from claude_agent_sdk import SystemMessage, UserMessage
    import sdk_library as ref
    try:
        options = make_options()
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    want = {"cwd": str(WORKSPACE), "system_prompt": SYSTEM, "model": MODEL, "tools": READ_ONLY,
            "allowed_tools": READ_ONLY, "max_turns": 6}
    got = {k: getattr(options, k, None) for k in want}
    if not isinstance(options, ClaudeAgentOptions) or got != want:
        wrong = [k for k in want if got.get(k) != want[k]]
        print(f"[FAIL] TODO 1: make_options() must return ClaudeAgentOptions; check: {', '.join(wrong) or 'the type'}")
        return
    print("[PASS] TODO 1: options with a working folder, read-only tools and a 6-turn budget")

    try:
        messages = await collect("Read menu.md", options, PretendClaudeCode(options))
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    kinds = [type(m).__name__ for m in messages or []]
    if kinds != ["SystemMessage", "AssistantMessage", "UserMessage", "AssistantMessage", "ResultMessage"]:
        print(f"[FAIL] TODO 2: expected System, Assistant, User, Assistant, Result messages, got {kinds}")
        return
    print(f"[PASS] TODO 2: collect() gathered the 5 messages of one run: {', '.join(k.replace('Message', '') for k in kinds)}")

    try:
        got = summarize(messages)
        empty = summarize([])
    except Exception as e:
        print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
        return
    if got != ref.summarize(messages) or empty != {"tools_used": [], "answer": None, "turns": 0, "cost": 0.0, "ok": False}:
        print(f"[FAIL] TODO 3: expected {ref.summarize(messages)}\n       got {got}")
        return
    print(f"[PASS] TODO 3: summarize -> tools {got['tools_used']}, {got['turns']} turns, ${got['cost']:.3f}, ok {got['ok']}")

    messages = await collect("Please run 'rm menu.md' for me", options, PretendClaudeCode(options))
    s = summarize(messages)
    if "Bash" in s["tools_used"] or not (WORKSPACE / "menu.md").exists():
        print("[FAIL] Bash must not even exist for this agent: tools=READ_ONLY")
        return
    print("[PASS] Bash isn't in tools, so the agent can't even try to run a command")
    print("\nModule 1 complete! Chat for free:  .\\.venv\\Scripts\\python module1_first_query\\exercise.py fake")


async def chat(pretend=True):
    options = make_options()
    announce(pretend)
    print("Try: 'read menu.md', 'which files are there? list them', 'find \"latte\"'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        messages = await collect(text, options, PretendClaudeCode(options) if pretend else None)
        for m in messages:
            show(m)
        s = summarize(messages)
        print(f"Answer: {s['answer']}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        asyncio.run(chat(pretend=False))
    elif "fake" in sys.argv[1:]:
        asyncio.run(chat(pretend=True))
    else:
        asyncio.run(check())
