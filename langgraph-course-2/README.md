# LangGraph Course 2: Putting Claude in the graph (≈ 75 min)

**Who this is for:** you finished Course 1. You can build graphs with nodes, routers, loops,
reducers and a checkpointer.
**What you'll be able to do after this course:** build a real AI agent with LangGraph. It talks
with Claude, remembers the conversation, uses your Python functions as tools, and asks a human
for permission before doing anything risky.

> **Same skeleton, new brain.** In Course 1 your nodes made decisions with `if "refund" in text`.
> Now a node can ask Claude instead. Everything else (state, edges, routers, loops, memory)
> works exactly as you learned it. That's the payoff of learning the skeleton first.

---

## The big idea

```
          Course 1                                Course 2
   ┌───────────────────┐                  ┌───────────────────────┐
   │ node = your code  │      ───►        │ node = your code that │
   │ (if / else)       │                  │ asks Claude           │
   └───────────────────┘                  └───────────────────────┘
```

| New concept | What it is | Course 1 idea it builds on |
|---|---|---|
| **LLM call** | Sending a list of messages to Claude and getting a reply | a node returning a value |
| **Messages** | The conversation as a list of `{"role": ..., "content": ...}` dicts | a list in the state |
| **Chat memory** | Keeping that list across turns | reducer + checkpointer |
| **Tools** | Python functions Claude can ask you to run | router + loop |
| **Human approval** | Pausing the graph until a person says yes or no | checkpointer |

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [Claude inside a node](module1_first_llm_call/LESSON.md) | 15 min | an "explain like I'm 5" graph |
| 2 | [A chatbot with memory](module2_chat_memory/LESSON.md) | 15 min | a chatbot that remembers your name |
| 3 | [Tools: the agent loop](module3_tools/LESSON.md) | 20 min | a shop assistant that looks up prices and does math |
| 4 | [Human in the loop](module4_human_approval/LESSON.md) | 15 min | an assistant that asks before placing an order |
| ★ | [Final challenge](final_challenge/LESSON.md) | 10 min to start, then homework | a Claude-powered to-do assistant |

---

## Setup (first time only, 5 min)

You need **Python 3.10 or newer** and **VS Code**, as in Course 1.

1. Double-click **`setup.cmd`** in this folder. It creates `.venv` and installs LangGraph and the
   Anthropic SDK.
2. **API key (optional, only for `live` mode, see below).** You can do the *whole* course without
   one, because the self-checks use a free fake Claude. To talk to the real Claude, create an
   API key at [platform.claude.com](https://platform.claude.com) (the account needs credits) and
   put it in a file called `.env`, either in this course folder or in the folder that contains it:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```
   **Never share or commit your `.env` file**: the key is like a password, and calls with it
   cost money.
3. In VS Code: **File → Open Folder…** → choose this course folder, then open a terminal
   (**Terminal → New Terminal**).

> On Mac/Linux: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, and use
> `.venv/bin/python` instead of `.\.venv\Scripts\python` in the commands.

---

## How each module works: two ways to run

Every exercise can run in two modes:

| Mode | Command | Uses | Cost |
|---|---|---|---|
| **Self-check** | `.\.venv\Scripts\python module1_first_llm_call\exercise.py` | a *fake* Claude with scripted answers | free |
| **Live** | `.\.venv\Scripts\python module1_first_llm_call\exercise.py live` | the *real* Claude | a few cents per conversation |
| **Fake chat** (Modules 3, 4 and final challenge) | `.\.venv\Scripts\python module3_tools\exercise.py fake` | a rule-based *pretend* Claude you can chat with | free |

The **fake chat** lets you try your shop agent interactively without an API key. The pretend
Claude isn't smart: it spots product names and numbers in your question and asks for tools the
same way the real one would, so you can watch your agent loop and approvals work.

1. Read the module's `LESSON.md`.
2. Fill in every `# TODO` in `exercise.py`.
3. Run the **self-check** until everything says `[PASS]`. The fake Claude always gives the same
   answers, so the check can tell exactly whether your graph did the right thing.
4. Then run it **live** and talk to the real Claude. Its answers will vary; that's normal.
5. Stuck for more than 5 minutes? Look in `solutions/`.

> **Why a fake Claude?** A real AI gives slightly different answers every time, so you can't
> test against an exact answer. Real projects test this way too: they swap the AI for a
> predictable stand-in while testing the program around it.

The model used everywhere is set in one line in [course_helpers.py](course_helpers.py) (`MODEL = ...`).

---

## Progress tracker

- [ ] Module 1: self-check passes, tried live
- [ ] Module 2: self-check passes, chatted live
- [ ] Module 3: self-check passes, asked the shop assistant live
- [ ] Module 4: self-check passes, approved and declined an order live
- [ ] Final challenge: my to-do assistant works live
