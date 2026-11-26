# LangGraph Course 5: Agent Skills (≈ 75 min)

**Who this is for:** you finished Course 2. You can build a LangGraph agent with Claude, tools and memory.
**What you'll be able to do after this course:** give an agent **skills**: folders of know-how
(instructions, reference files and tools) that it discovers by itself and loads only when a
question needs them. Adding an ability then means **adding a folder**, not changing the agent.

---

## The big idea: progressive disclosure

```
 level 1 · always          level 2 · when relevant          level 3 · when the instructions say so
┌──────────────────────┐   ┌─────────────────────────────┐   ┌──────────────────────────────────┐
│ catalog: name +      │──►│ load_skill("shipping-…")    │──►│ rates.md, calculate_shipping()   │
│ description of EVERY │   │ → that skill's instructions │   │ → files and tools of that skill  │
│ skill (short)        │   └─────────────────────────────┘   └──────────────────────────────────┘
└──────────────────────┘
```

A skill is a folder with a `SKILL.md` file (frontmatter `name` + `description`, then instructions),
the same format Agent Skills use in Claude Code and on the Claude platform. You build the machinery
in LangGraph yourself.

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [What a skill is](module1_skill_files/LESSON.md) | 15 min | a reader for `SKILL.md` files and the skill catalog |
| 2 | [Loading skills on demand](module2_load_on_demand/LESSON.md) | 20 min | an agent with a `load_skill` tool and a `loaded` list in its state |
| 3 | [Skills that bring files and tools](module3_skill_tools/LESSON.md) | 25 min | tool lists that grow as skills load, and safe file reading |
| ★ | [Write your own skill](final_challenge/LESSON.md) | 15 min, then homework | a `brew-ratio` skill the agent picks up without code changes |

The sample skills in [skills/](skills/) belong to Cerro Verde Coffee, the fictional shop from Course 4.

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
| **Self-check** | `.\.venv\Scripts\python module2_load_on_demand\exercise.py` | checks your code with a fake Claude | free |
| **Try** (Module 1) | `.\.venv\Scripts\python module1_skill_files\exercise.py try` | prints your skill catalog | free |
| **Fake** (Modules 2, 3, ★) | `.\.venv\Scripts\python module3_skill_tools\exercise.py fake` | chat; a *pretend* Claude loads skills and uses their tools | free |
| **Live** (Modules 2, 3, ★) | `.\.venv\Scripts\python module3_skill_tools\exercise.py live` | the real Claude | a few cents |

`skills_library.py` holds ready-made versions of Modules 1–3 (the final challenge uses it). Treat it like
a solution: don't read it until you've done those modules.

---

## Progress tracker

- [ ] Module 1: my catalog prints correctly in `try` mode
- [ ] Module 2: the agent loads the right skill (and only that one)
- [ ] Module 3: calculate_shipping appears after the skill loads; `../` paths are refused
- [ ] Final challenge: my brew-ratio skill works without touching the graph
