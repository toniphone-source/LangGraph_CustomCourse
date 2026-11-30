# Course 8: The Claude Agent SDK (≈ 110 min)

**Who this is for:** you finished Course 6 (the harness you built by hand). Course 2 is the minimum.
**What you'll be able to do after this course:** build agents with the **Claude Agent SDK**, which is
Claude Code as a Python library: custom tools, permission callbacks, hooks, subagents, sessions and
budgets, all as configuration. And you'll know when to use it instead of your own LangGraph harness.

This course doesn't use LangGraph. It's the vendor's ready-made harness, next to the one you built.

---

## The big idea: same parts, configured instead of built

```
                  ┌─────────────── Claude Code (the SDK runs it for you) ───────────────┐
query(prompt, ──► │ loop · built-in tools · hooks → rules → mode → can_use_tool · subagents │ ──► messages
      options)    │ compaction · sessions · max_turns · max_budget_usd                      │     ... ResultMessage
                  └──────────▲───────────────────────▲──────────────────────▲─────────────┘
                     your @tool functions    your hook functions    your can_use_tool callback
```

Everything you built by hand in Course 6 has a switch here. You write the parts that are specific to the
customer: their tools, their rules, their specialists.

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [Your first agent with query()](module1_first_query/LESSON.md) | 20 min | options, an `async for` over messages, a run summary |
| 2 | [Custom tools](module2_custom_tools/LESSON.md) | 20 min | `@tool` functions and an in-process MCP server |
| 3 | [Permissions and hooks](module3_permissions_hooks/LESSON.md) | 25 min | a `can_use_tool` callback, PreToolUse/PostToolUse hooks |
| 4 | [Subagents, sessions and budgets](module4_subagents_sessions/LESSON.md) | 20 min | a subagent, `resume`, `max_budget_usd` |
| ★ | [The shop operations agent](final_challenge/LESSON.md) | 25 min, then homework | everything together, plus "built vs configured" |

The agent works in [workspace/](workspace/), the Cerro Verde Coffee files from Course 6.

---

## Setup (first time only)

You need **Python 3.10 or newer** and **VS Code**. Keep this folder at a **short path**
(e.g. `C:\LangGraph\...`): very long Windows paths can break the setup.

1. Double-click **`setup.cmd`**. It creates `.venv` and installs the Claude Agent SDK (it includes its own
   copy of Claude Code, so the download is large).
2. **Free mode needs nothing else.** `live` mode starts the real Claude Code: put `ANTHROPIC_API_KEY=sk-ant-...`
   in a `.env` file in this folder or its parent (never share that file). It costs money.
3. In VS Code: **File → Open Folder…** → this folder, then open a terminal.

---

## How to run the exercises

| Mode | Command (example) | What it does | Cost |
|---|---|---|---|
| **Self-check** | `.\.venv\Scripts\python module1_first_query\exercise.py` | checks your code through the real SDK | free |
| **Fake** | `.\.venv\Scripts\python module1_first_query\exercise.py fake` | chat with a *pretend* Claude Code | free |
| **Live** | `.\.venv\Scripts\python module1_first_query\exercise.py live` | the real Claude Code | money |

**How free mode works:** `query()` accepts a `transport`, the thing on the other end of its message stream.
`PretendClaudeCode` (in `course_helpers.py`) speaks the same protocol as Claude Code, so your options,
tools, hooks and callbacks run inside the real SDK. Only Claude's choices are fake: it picks tools by
matching your words, and `Bash` is simulated (it never runs a command).

`sdk_library.py` holds ready-made versions of Modules 1–4. Treat it like a solution.

---

## Progress tracker

- [ ] Module 1: my agent reads files, and can't run commands
- [ ] Module 2: Claude Code calls my get_price and place_order
- [ ] Module 3: secrets/ is blocked even for an allowed tool; big orders are denied
- [ ] Module 4: a subagent answers, and the next question remembers the first
- [ ] Final challenge: a hook is the only thing that stops a huge pre-approved order
