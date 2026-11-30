# LangGraph Course 6: Build an agent harness (≈ 110 min)

**Who this is for:** you finished Course 2. You can build a LangGraph agent with Claude, tools and memory.
**What you'll be able to do after this course:** build the **harness** around an agent: the loop, the
tool runner, the guard rails and the context management that make an agent safe to hand to a customer.
It's a small version of what Claude Code does around Claude.

---

## The big idea: the model decides, the harness controls

```
            ┌──────────────────────────── the harness (your code) ────────────────────────────┐
question ──►│ compact? ─► Claude ─► budget left? ─► hooks ─► permission rules ─► run the tool │──► answer
            │                ▲                                      (ask you?)        │         │
            │                └──────────── tool results (errors too, truncated) ◄─────┘         │
            │   audit log · token count · cost                                                 │
            └──────────────────────────────────────────────────────────────────────────────────┘
```

Claude chooses *which* tool to call. The harness decides *whether it may run*, *how often*, *what it
costs*, and *what Claude gets to see*.

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [The agent loop, with a budget](module1_agent_loop/LESSON.md) | 20 min | step budget, stop reasons, token and cost tracking |
| 2 | [A tool runner that never crashes](module2_tool_runner/LESSON.md) | 20 min | a tool registry, input validation, error results, truncation, parallel calls |
| 3 | [Permissions and hooks](module3_permissions_hooks/LESSON.md) | 25 min | allow/ask/deny rules, pre- and post-hooks, approvals, an audit log |
| 4 | [Managing the context window](module4_context/LESSON.md) | 20 min | token estimates and compaction at turn boundaries |
| ★ | [Your own mini Claude Code](final_challenge/LESSON.md) | 25 min, then homework | everything together, plus an exact-edit tool |

The agent works on the files of Cerro Verde Coffee in [workspace/](workspace/). The self-checks work on a
temporary copy, so they never change your files. The chat modes do change them.

---

## Setup (first time only)

You need **Python 3.10 or newer** and **VS Code**. Keep this folder at a **short path**
(e.g. `C:\LangGraph\...`): very long Windows paths can break the setup.

1. Double-click **`setup.cmd`**. It creates `.venv` and installs LangGraph and the Anthropic SDK.
2. **API key: optional.** Everything runs for free. Only `live` mode needs a key, in a `.env` file in
   this folder or its parent: `ANTHROPIC_API_KEY=sk-ant-...`. Never share that file.
3. In VS Code: **File → Open Folder…** → this folder, then open a terminal.

---

## How to run the exercises

| Mode | Command (example) | What it does | Cost |
|---|---|---|---|
| **Self-check** | `.\.venv\Scripts\python module1_agent_loop\exercise.py` | checks your code with a fake Claude | free |
| **Fake** | `.\.venv\Scripts\python module1_agent_loop\exercise.py fake` | chat; a *pretend* Claude picks tools from your words | free |
| **Live** | `.\.venv\Scripts\python module1_agent_loop\exercise.py live` | the real Claude | a few cents |

`harness_library.py` holds ready-made versions of Modules 1–4 (later modules build on it). Treat it like a
solution: don't read it until you've done those modules.

---

## Progress tracker

- [ ] Module 1: "list the files forever" stops after 5 steps
- [ ] Module 2: a missing file is an error result, not a crash
- [ ] Module 3: secrets are denied, `..` is blocked, unknown writes ask me first
- [ ] Module 4: the chat compacts itself after a few questions
- [ ] Final challenge: my mini Claude Code edits notes freely and asks before touching the menu
