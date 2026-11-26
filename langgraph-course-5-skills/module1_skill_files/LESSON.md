# Module 1: What a skill is, and reading skills from disk (15 min)

## The problem skills solve

Your agents so far got all their know-how from **one system prompt**. That works for one job.
But a real assistant needs many: shipping rules, the return policy, how to write in the brand's
voice, how to format a quote… Put all of that into every request and the prompt grows huge:
slower, more expensive, and harder for the model to focus.

**Skills** fix this. A skill is a **folder** that packages the know-how for one job:

```
skills/
├── brand-voice/
│   └── SKILL.md              instructions only
├── returns-helper/
│   ├── SKILL.md              instructions
│   └── policy.md             + a reference file
└── shipping-calculator/
    ├── SKILL.md              instructions
    ├── rates.md              + a reference file
    └── tools.py              + a tool (Python code)
```

## Progressive disclosure: the key idea

The agent does **not** read every skill up front. It sees only a short **catalog**: one line per
skill, its name and *when to use it*:

```
- brand-voice: Write replies in Cerro Verde Coffee's friendly brand voice. Use when writing ...
- returns-helper: Explain the return and refund policy ... Use when a customer wants to return ...
- shipping-calculator: Calculate the shipping cost ... Use when a customer asks how much shipping costs ...
```

When a question matches, the agent **loads** that one skill's full instructions (Module 2), and
only then its files or tools (Module 3). It's like a chef who knows which cookbook to open
without memorizing every recipe.

| Level | What the agent sees | When |
|---|---|---|
| 1 | name + description of **every** skill | always (in the system prompt) |
| 2 | the full instructions of **one** skill | when a question needs it |
| 3 | that skill's files and tools | when the instructions call for them |

This is the same design as **Agent Skills** in Claude Code and the Claude platform, which use the
same `SKILL.md` format. In this course you build the machinery yourself, in LangGraph.

## The SKILL.md format

```markdown
---
name: returns-helper
description: Explain the return and refund policy ... Use when a customer wants to return something.
---
# Returns helper

1. Read policy.md before answering. Never guess the rules.
2. ...
```

- Between the two `---` lines is the **frontmatter**: `key: value` lines with the skill's
  `name` and `description`.
- Everything after it is the **body**: the instructions, in plain Markdown.
- The **description** is the most important line you write. The agent decides when to load a skill
  from it alone, so say **what** the skill does and **when** to use it.

## Parsing it with string tools you know

```python
text = path.read_text(encoding="utf-8")
text.startswith("---\n")          # True if the file begins with a frontmatter block
end = text.find("\n---", 4)       # position of the closing "---" (search after the first one)
header = text[4:end]              # "name: returns-helper\ndescription: ..."
body = text[end + 4:].strip()     # everything after the closing "---"

key, sep, value = "name: returns-helper".partition(":")
# key = "name", sep = ":", value = " returns-helper"   (.strip() removes the space)
```

`.partition(":")` splits at the **first** colon only, so a description containing a colon stays
whole. `.find()` returns `-1` when it doesn't find anything.

---

## ✏️ Your task

Write the skill reader in [exercise.py](exercise.py), then look at the catalog it builds:

```powershell
.\.venv\Scripts\python module1_skill_files\exercise.py          # self-check
.\.venv\Scripts\python module1_skill_files\exercise.py try      # print the catalog
```

Open the three skill folders in [skills/](../skills/) and read them: they're short.

**Bonus 1:** make `load_skill` raise a clear `ValueError` when the frontmatter has no
`description`, e.g. `"skills/x/SKILL.md has no description"`. A skill without a description can
never be chosen, so it's better to fail loudly.
