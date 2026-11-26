# LangGraph from Scratch — Course 1 (1 hour)

**Who this is for:** you know basic Python (`if/else`, `while`, variables) and have never used LangGraph.
**What you'll be able to do after 1 hour:** build a LangGraph app that makes decisions, repeats steps in a loop, and remembers things between runs.

> **Why no AI model in this course?** LangGraph is the *skeleton* of an AI agent: it decides
> which step runs next. That skeleton works the same with or without an AI model, so you'll
> learn it with plain Python first: no API keys, no cost, results you can predict.
> In Course 2 we put a real LLM inside the skeleton you built.

---

## The big idea (read this first, 2 minutes)

A LangGraph program is a **flowchart that runs**.

```
   START ──► [ step A ] ──► [ step B ] ──► END
```

You only need 3 concepts:

| Concept | What it is | In plain Python terms |
|---|---|---|
| **State** | The data passed from step to step | A `dict` |
| **Node** | One step of work | A function that receives the dict and returns the changes |
| **Edge** | An arrow saying "after this, go there" | The order your code runs in, plus `if/else` and `while` |

Everything else in this course builds on those three.

---

## Schedule

| # | Module | Time | You will learn | Python idea it maps to |
|---|---|---|---|---|
| 0 | [Warm-up](module0_warmup/LESSON.md) | 5 min | functions, dicts, `TypedDict` | (what you need) |
| 1 | [Your first graph](module1_first_graph/LESSON.md) | 10 min | State, nodes, edges, `compile`, `invoke` | running lines in order |
| 2 | [Decisions](module2_decisions/LESSON.md) | 15 min | conditional edges (routing) | `if / elif / else` |
| 3 | [Loops](module3_loops/LESSON.md) | 15 min | edges that go backwards, safety limits | `while` |
| 4 | [Memory](module4_memory/LESSON.md) | 10 min | reducers + checkpointer (memory between runs) | appending to a list |
| ★ | [Final challenge](final_challenge/LESSON.md) | 5 min to start, then homework | combine everything into a chatbot | all of the above |

---

## Setup (first time only, 3 min)

You need **Python 3.10 or newer** ([python.org/downloads](https://www.python.org/downloads/); on
Windows tick *"Add python.exe to PATH"* during install) and **VS Code**.

1. Double-click **`setup.cmd`** in the course folder. It creates a private Python environment
   called `.venv` and installs LangGraph into it.
2. In VS Code: **File → Open Folder…** → choose the course folder.
3. Open the terminal in VS Code (**Terminal → New Terminal**). It starts in the course folder,
   which is where every run command on this page expects to be.

> On Mac/Linux, instead of `setup.cmd` run: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
> and in the run commands use `.venv/bin/python` instead of `.\.venv\Scripts\python`.

---

## How each module works

1. Read `LESSON.md` (3–5 min). It has a short explanation and a working example.
2. Open `exercise.py` and fill in every `# TODO`.
3. Run it. The bottom of each exercise checks your work and prints `[PASS]` or `[FAIL]` with a hint.
4. Stuck for more than 5 minutes? Open the matching file in `solutions/`. Try first, though:
   the struggle is where the learning happens.

### Running an exercise

Open a terminal in VS Code (`Ctrl + ö` / `Ctrl + backtick`) and run:

```powershell
cd C:\LocalRepo\Toni\langgraph-course
.\.venv\Scripts\python module1_first_graph\exercise.py
```

`.venv` is the private Python environment that `setup.cmd` created, with LangGraph installed.
Running with `.\.venv\Scripts\python` makes sure LangGraph is found.

> **Tip:** In VS Code press `Ctrl+Shift+P` → "Python: Select Interpreter" → choose the one in
> `langgraph-course\.venv`. Then the ▶ Run button uses it too.

---

## Progress tracker

Tick these off as you go (edit this file and change `[ ]` to `[x]`):

- [ ] Module 0: warm-up passes
- [ ] Module 1: first graph passes
- [ ] Module 2: router passes
- [ ] Module 3: guessing loop passes
- [ ] Module 4: shopping list memory passes
- [ ] Final challenge: chatbot runs and I've chatted with it
- [ ] Bonus tasks attempted: ___ / 5

When you finish, ask Claude: *"Review my LangGraph course exercises"* to get feedback on your
code, then *"Start LangGraph Course 2"* to plug in a real AI model.
