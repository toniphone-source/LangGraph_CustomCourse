"""
Module 4: Subagents, sessions and budgets
    main agent ──Agent tool──► "menu-checker" subagent (its own prompt, its own context, only Read + Grep)
         ▲                          │  its messages carry parent_tool_use_id = the Agent call's id
         └────── its final answer ──┘  (only the answer comes back, not its whole conversation)

    query #1 ─► ResultMessage.session_id ─► query #2 with resume=session_id ─► the same conversation continues
    max_budget_usd ─► the run stops with subtype "error_max_budget_usd" and query() raises ResultError

Self-check (free, pretend Claude Code):  .venv/Scripts/python module4_subagents_sessions/exercise.py
Chat (free, pretend Claude Code):       .venv/Scripts/python module4_subagents_sessions/exercise.py fake
Live (real Claude Code, costs money):   .venv/Scripts/python module4_subagents_sessions/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import asyncio
import dataclasses
from claude_agent_sdk import (AgentDefinition, AssistantMessage, ClaudeAgentOptions, ResultError, ResultMessage,
                              ToolUseBlock, query)
from course_helpers import MODEL, WORKSPACE, PretendClaudeCode, announce, show
from sdk_library import SYSTEM, summarize   # Module 1, ready-made
# -----------------------------------------------------------------------------


# TODO 1: one subagent, as a dict {name: AgentDefinition(...)}:
#   "menu-checker": AgentDefinition(
#       description="Checks the shop menu (menu.md) for items and prices. Use it for any question about the menu.",
#       prompt="You check menu.md and answer with the exact items and prices you find there.",
#       tools=["Read", "Grep"])
#   The description is how the main agent decides WHEN to use it; tools limits what it CAN do.
AGENTS = {}


# TODO 2: make_options(**changes) -> ClaudeAgentOptions with
#   cwd=str(WORKSPACE), system_prompt=SYSTEM, model=MODEL, max_turns=6,
#   tools=["Read", "Grep", "Agent"]       (Agent is the tool that starts a subagent)
#   allowed_tools=["Read", "Grep", "Agent"], agents=AGENTS, max_budget_usd=0.05
#   ...and then apply **changes on top, so make_options(max_budget_usd=0.001) changes just that one.
#   HINT: build a dict of the defaults, settings.update(changes), then ClaudeAgentOptions(**settings)
def make_options(**changes):
    pass


# TODO 3: who_did_what(messages) -> one line per tool call, in order:
#   f"{'subagent' if message.parent_tool_use_id else 'main'}: {block.name}"
#   for every ToolUseBlock in every AssistantMessage.
#   EXAMPLE
#     "Ask the menu-checker for the latte price"  ->  ["main: Agent", "subagent: Read"]
def who_did_what(messages):
    pass


# TODO 4: safe_collect(prompt, options, transport=None) -> (messages, error)
#   Like Module 1's collect, but when the run ends with an error result (max turns, budget, ...) query() RAISES
#   a ResultError after yielding the ResultMessage. Catch it (except ResultError as e) and return
#   (the messages so far, str(e)). No error -> (messages, None).
async def safe_collect(prompt, options, transport=None):
    pass


# TODO 5: two_questions(first, second, transport_for) -> (answer_1, answer_2, same_session)
#   1. messages_1, _ = await safe_collect(first, make_options(), transport_for(make_options()))
#      session_id = the .session_id of the ResultMessage in messages_1
#   2. options_2 = make_options(resume=session_id)      (resume = continue that conversation)
#      messages_2, _ = await safe_collect(second, options_2, transport_for(options_2))
#   Return the two .result texts and whether both ResultMessages have the same session_id.
#   (transport_for(options) gives the transport: a PretendClaudeCode, or None for live mode)
async def two_questions(first, second, transport_for):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
async def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    from course_helpers import Nok, arun_todo_tests, expect, ready_made, solution
    sol = solution("module4_subagents_sessions")

    async def todo1():
        menu = AGENTS.get("menu-checker") if isinstance(AGENTS, dict) else None
        expect(isinstance(menu, AgentDefinition) and sorted(menu.tools or []) == ["Grep", "Read"]
               and "menu" in (menu.description or "").lower(),
               "AGENTS needs 'menu-checker': AgentDefinition(description=..., prompt=..., tools=['Read', 'Grep'])")
        return "the menu-checker subagent (Read + Grep only)"

    async def todo2():
        options, cheap = make_options(), make_options(max_budget_usd=0.001)
        expect(isinstance(options, ClaudeAgentOptions) and isinstance(cheap, ClaudeAgentOptions),
               f"make_options() must return ClaudeAgentOptions(...), got {options!r}")
        expect(options.agents is AGENTS and "Agent" in (options.tools or []) and options.max_budget_usd == 0.05
               and cheap.max_budget_usd == 0.001 and cheap.agents is AGENTS,
               "check tools (with Agent), agents=AGENTS, max_budget_usd=0.05, and that **changes override")
        return "options with a subagent and a $0.05 budget (make_options(...) can change any of them)"

    async def todo3():
        options = sol.make_options()
        messages = [m async for m in query(prompt="Ask the menu-checker to read menu.md", options=options,
                                           transport=PretendClaudeCode(options))]
        got = who_did_what(messages)
        expect(got == ["main: Agent", "subagent: Read"], f"expected ['main: Agent', 'subagent: Read'], got {got}")
        return f"{got}: the main agent delegated, the subagent read the file"

    async def todo4():
        cheap, options = sol.make_options(max_budget_usd=0.001), sol.make_options()
        try:
            out = await safe_collect("Read menu.md, orders.csv and todo.md", cheap, PretendClaudeCode(cheap))
        except Exception as e:
            raise Nok(f"safe_collect must catch the ResultError, got {type(e).__name__}: {e}")
        expect(isinstance(out, (tuple, list)) and len(out) == 2, f"safe_collect should return (messages, error), got {out!r}")
        messages, error = out
        result = next((m for m in messages or [] if isinstance(m, ResultMessage)), None)
        expect(error and result is not None and result.subtype == "error_max_budget_usd",
               f"with a $0.001 budget the run should stop (error_max_budget_usd) and return the error text; got error={error!r}")
        ok_messages, ok_error = await safe_collect("Read menu.md", options, PretendClaudeCode(options))
        expect(ok_error is None and ok_messages, f"a normal run should return (messages, None), got error {ok_error!r}")
        return "the budget stopped a run, and safe_collect returned the error instead of crashing"

    async def todo5():
        with ready_made(globals(), make_options=sol.make_options, safe_collect=sol.safe_collect, AGENTS=sol.AGENTS):
            out = await two_questions("Read menu.md", "What did I ask before?", PretendClaudeCode)
        expect(isinstance(out, (tuple, list)) and len(out) == 3,
               f"two_questions should return (answer_1, answer_2, same_session), got {out!r}")
        a1, a2, same = out
        expect(same and "Read menu.md" in (a2 or ""),
               f"the second question should resume the same session and remember the first; got {a2!r}")
        return f"resumed the session: {a2!r}"

    await arun_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4), (5, todo5)],
                          "Module 4 complete! Chat for free:  .\\.venv\\Scripts\\python module4_subagents_sessions\\exercise.py fake",
                          ".\\.venv\\Scripts\\python module4_subagents_sessions\\exercise.py")


async def chat(pretend=True):
    announce(pretend)
    print("Every question continues the same session (resume). Try: 'ask the menu-checker for the latte price',\n"
          "'read todo.md', 'what did I ask before?'. Type 'quit' to exit.\n")
    session_id = None
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        options = make_options(resume=session_id) if session_id else make_options()
        messages, error = await safe_collect(text, options, PretendClaudeCode(options) if pretend else None)
        for m in messages:
            show(m)
        for line in who_did_what(messages):
            print(f"   [{line}]")
        result = next((m for m in messages if isinstance(m, ResultMessage)), None)
        if result:
            session_id = result.session_id
        print(f"Answer: {result.result if result else None}" + (f"\n   ! {error}" if error else "") + "\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        asyncio.run(chat(pretend=False))
    elif "fake" in sys.argv[1:]:
        asyncio.run(chat(pretend=True))
    else:
        asyncio.run(check())
