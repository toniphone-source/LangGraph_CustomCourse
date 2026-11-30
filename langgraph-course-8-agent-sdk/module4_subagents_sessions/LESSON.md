# Module 4: Subagents, sessions and budgets (20 min)

Three things you need as soon as an agent does real work for a customer: splitting work across
specialists, continuing a conversation later, and a hard limit on spending.

## Subagents: a specialist with its own context

```
main agent ──Agent tool──► "menu-checker" (its own system prompt, its own fresh context, only Read + Grep)
     ▲                           │ every message it produces has parent_tool_use_id = the Agent call's id
     └───── only its final answer comes back
```

```python
AGENTS = {"menu-checker": AgentDefinition(
    description="Checks the shop menu (menu.md) ... Use it for any question about the menu.",
    prompt="You check menu.md and answer with the exact items and prices you find there.",
    tools=["Read", "Grep"])}

ClaudeAgentOptions(..., tools=["Read", "Grep", "Agent"], agents=AGENTS)
```

- The **description** is how the main agent decides when to delegate (like a skill's description in Course 5).
- **`tools`** limits what the subagent can do: a reviewer that can't write, a stock-keeper that only checks stock.
- **Context isolation**: the subagent can read ten files; only its short answer enters the main
  conversation. That's the same benefit as the Course 3 agent team, with the wiring done for you.

Messages from inside a subagent have `parent_tool_use_id` set, so you can tell who did what.

## Sessions: continue a conversation

Every run has a `session_id` (on the `ResultMessage`). Start the next `query()` with
`resume=session_id` and Claude Code continues the same conversation, like the checkpointer + `thread_id`
in Course 1. (For a long back-and-forth in one program, the SDK also has `ClaudeSDKClient`, which keeps
the session open between questions.)

## Budgets: stop before it gets expensive

`max_turns` limits steps; **`max_budget_usd`** limits money, subagents included. When a limit is hit, the
run ends with an error `ResultMessage` (`subtype` `"error_max_turns"` or `"error_max_budget_usd"`) and
then `query()` **raises** a `ResultError`. So wrap it: you keep the messages you got so far and can tell
the user what happened, instead of crashing.

---

## ✏️ Your task

In [exercise.py](exercise.py): `AGENTS`, `make_options(**changes)`, `who_did_what`, `safe_collect` and
`two_questions`.

```powershell
.\.venv\Scripts\python module4_subagents_sessions\exercise.py          # self-check (free)
.\.venv\Scripts\python module4_subagents_sessions\exercise.py fake     # chat, free (every question resumes the session)
```

Try `ask the menu-checker for the latte price` (watch `[main: Agent]` then `[subagent: Read]`), then
`what did I ask before?` (it remembers, thanks to `resume`).

**Bonus 4:** add a second subagent, `"todo-keeper"`, that only reads `todo.md`, and ask a question that
needs both subagents.
