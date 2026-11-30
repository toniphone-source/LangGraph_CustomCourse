# LangGraph Course 7: Evals, or proving an agent works (≈ 115 min)

**Who this is for:** you finished Course 2 (Course 6 helps too). You can build a LangGraph agent with tools.
**What you'll be able to do after this course:** build an **eval harness**: test cases, code graders,
trajectory checks, a Claude judge you've measured, and a graph that compares two versions of an agent
over many runs and tells you whether the new one may ship.

---

## The big idea: every change is a hypothesis

```
 a change to the agent ──► run the SAME suite on old and new, several times ──► compare case by case
 (prompt, tool, model)       answer graders · trajectory checks · judge          pass rate · pass^k · regressions
                                                                                      │
                                                                     gate: ship / don't ship
```

"It looked fine when I tried it" is a feeling. An eval is evidence, and it's what a customer will ask you for.

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [Test cases and code graders](module1_cases_graders/LESSON.md) | 20 min | a JSONL suite, four graders, a scored report by tag |
| 2 | [Grading what the agent did](module2_trajectory/LESSON.md) | 20 min | checks on tool calls: called, not called, order, step count |
| 3 | [Claude as a judge](module3_llm_judge/LESSON.md) | 25 min | a rubric judge with structured output, and its calibration |
| 4 | [Comparing versions with an eval graph](module4_compare/LESSON.md) | 25 min | a map-reduce graph with `Send`, trials, regressions, a gate |
| ★ | [Ship it or not?](final_challenge/LESSON.md) | 25 min, then homework | your own suite for a new feature, and a release decision |

The system under test is the Cerro Verde Coffee shop agent (`course_helpers.py`), with two prompt
versions. The test data is in [evals/](evals/).

---

## Setup (first time only)

You need **Python 3.10 or newer** and **VS Code**. Keep this folder at a **short path**
(e.g. `C:\LangGraph\...`): very long Windows paths can break the setup.

1. Double-click **`setup.cmd`**. It creates `.venv` and installs LangGraph and the Anthropic SDK.
2. **API key: optional.** Everything runs for free. Only `live` mode needs a key, in a `.env` file in
   this folder or its parent: `ANTHROPIC_API_KEY=sk-ant-...`. Never share that file. Evals make many
   calls, so live runs cost more than in other courses.
3. In VS Code: **File → Open Folder…** → this folder, then open a terminal.

---

## How to run the exercises

| Mode | Command (example) | What it does | Cost |
|---|---|---|---|
| **Self-check** | `.\.venv\Scripts\python module1_cases_graders\exercise.py` | checks your code | free |
| **Fake** | `.\.venv\Scripts\python module1_cases_graders\exercise.py fake` | runs the eval with a *pretend* Claude | free |
| **Live** | `.\.venv\Scripts\python module1_cases_graders\exercise.py live` | runs the eval with the real Claude | cents to a dollar |

The pretend Claude follows the rules it finds in a prompt, and flips a seeded coin where the prompt is
vague, so you see real-looking flaky results for free. `evals_library.py` holds ready-made versions of
Modules 1–4. Treat it like a solution.

---

## Progress tracker

- [ ] Module 1: my report shows the score per tag
- [ ] Module 2: I can see prompt v1 placing an order nobody confirmed
- [ ] Module 3: I measured my judge against human labels
- [ ] Module 4: one graph runs 48 evals and gates the release
- [ ] Final challenge: I decided whether v3 ships, and my suite proves it
