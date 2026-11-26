# LangGraph Course 3: Agent teams and a web UI (≈ 50 min)

**Who this is for:** you finished Course 2. You can build an agent with Claude, tools, memory
and human approval.
**What you'll be able to do after this course:** split work across a **team of agents** with a
router, and put an agent behind a **web page** that anyone can open in a browser.

---

## The big idea

```
   Module 1: a team of agents                    Module 2: a web page for your agent

                ┌─► [ shop ] (a subgraph)        Browser ──POST /chat──► your Flask server
 [ router ] ────┼─► [ translator ]                  ▲                         │
                └─► [ general ]                     └──── {"reply": "..."} ◄──┘ GRAPH.invoke(...)
```

| New concept | What it is | What it builds on |
|---|---|---|
| **Router agent** | Claude classifies a message and picks a specialist | Course 1's router, Course 2's LLM node |
| **Subgraph** | A whole compiled graph used as one step of another graph | Course 2's agent loop |
| **Web server (Flask)** | Python functions that answer requests from a browser | functions and dicts |
| **Approval in a web page** | `interrupt()` becomes Approve/Decline buttons | Course 2, Module 4 |

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [Multi-agent graphs](module1_multi_agent/LESSON.md) | 25 min | a router that hands work to a shop agent, a translator or a general assistant |
| 2 | [A web UI for your agent](module2_web_ui/LESSON.md) | 25 min | a browser chat page for your shop agent, with Approve/Decline buttons |

---

## Setup (first time only)

You need **Python 3.10 or newer** and **VS Code**, as in Courses 1 and 2.

1. Double-click **`setup.cmd`** in this folder. It creates `.venv` and installs LangGraph, the
   Anthropic SDK and Flask.
2. **API key: optional.** Everything works for free with the fake and pretend Claude. Only
   `live` mode needs a key, in a `.env` file in this folder or its parent:
   `ANTHROPIC_API_KEY=sk-ant-...`. **Never share or commit your `.env` file.**
3. In VS Code: **File → Open Folder…** → choose this course folder, then open a terminal.

---

## Three ways to run every exercise

| Mode | Command | Uses | Cost |
|---|---|---|---|
| **Self-check** | `.\.venv\Scripts\python module1_multi_agent\exercise.py` | a fake Claude with scripted answers | free |
| **Fake** | `.\.venv\Scripts\python module1_multi_agent\exercise.py fake` | a rule-based *pretend* Claude you can chat with | free |
| **Live** | `.\.venv\Scripts\python module1_multi_agent\exercise.py live` | the real Claude | a few cents |

In Module 2, `fake` and `live` start a **web server**: open **http://127.0.0.1:5000** in Chrome,
and stop the server with **Ctrl+C**.

The shop agent you built in Course 2 is included, ready-made, in
[course_helpers.py](course_helpers.py) (`build_shop_agent`).

---

## Progress tracker

- [ ] Module 1: self-check passes, chatted with the pretend team
- [ ] Module 2: self-check passes, ordered a coffee in the browser
- [ ] Bonus: my agent team behind the web page (Bonus 2b)
