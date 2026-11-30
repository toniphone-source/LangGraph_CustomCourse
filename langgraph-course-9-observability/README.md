# LangGraph Course 9: Cost, speed and debugging for agents (≈ 4 h)

**Who this is for:** you finished Course 2 (Courses 6 and 7 help a lot). You can build a LangGraph agent with tools.
**What you'll be able to do after this course:** say exactly what an agent costs per task and where the time
goes, debug a run that went wrong step by step, cut the cost several times over without losing quality, and
watch it all with daily metrics and alerts. These are the questions every customer asks once an agent is live.

---

## The big idea: you can't improve what you can't see

```
 measure                      understand                       improve                    keep it that way
 ─────────────────────────    ─────────────────────────────    ───────────────────────    ────────────────────
 usage → $ per call       →   traces: every step, its time  →  free wins first:        →  daily metrics,
 cost per task, p95           and cost; loops; first error;    cache, lean context,        alerts vs the usual,
 cost per COMPLETED task      replay from a checkpoint         then effort, model, batch   a dashboard
```

The system under test is the Cerro Verde Coffee **support agent** (`course_helpers.py`): a LangGraph agent with
an order lookup, a product search and the shop's policies, plus a 10-question eval so no saving is ever bought
with worse answers.

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [What one call costs](module1_call_cost/LESSON.md) | 20 min | the four token meters, prices, cost per call and per meter |
| 2 | [Tracing a run](module2_tracing/LESSON.md) | 30 min | spans, wrappers for nodes, tools and Claude, a timeline |
| 3 | [Cost per task](module3_cost_per_task/LESSON.md) | 25 min | one row per task, a JSONL log, percentiles, cost per completed task |
| 4 | [Where the time goes](module4_latency/LESSON.md) | 25 min | time in Claude vs tools, the slowest steps, parallel tools, p50/p95 |
| 5 | [Debugging an execution](module5_debugging/LESSON.md) | 30 min | loop detection, the first error, the checkpoint history, replay after a fix |
| 6 | [Cutting cost 1: caching and lean context](module6_caching/LESSON.md) | 30 min | finding a cache-breaker, prompt caching, narrow tools |
| 7 | [Cutting cost 2: effort, output, model, batch](module7_tradeoffs/LESSON.md) | 30 min | an effort sweep, short answers, a model router, all on the eval |
| 8 | [Monitoring and alerts](module8_monitoring/LESSON.md) | 25 min | daily metrics, alerts against the usual, an HTML dashboard |
| ★ | [Five times cheaper, not one answer worse](final_challenge/LESSON.md) | 30 min, then homework | a measured optimization, one lever at a time |

---

## Setup (first time only)

You need **Python 3.10 or newer** and **VS Code**. Keep this folder at a **short path**
(e.g. `C:\LangGraph\...`): very long Windows paths can break the setup.

1. Double-click **`setup.cmd`**. It creates `.venv` and installs LangGraph and the Anthropic SDK.
2. **API key: optional.** Everything runs for free. Only `live` mode (Modules 1-4) needs a key, in a `.env` file
   in this folder or its parent: `ANTHROPIC_API_KEY=sk-ant-...`. Never share that file.
3. In VS Code: **File → Open Folder…** → this folder, then open a terminal.

---

## How to run the exercises

| Mode | Command (example) | What it does | Cost |
|---|---|---|---|
| **Self-check** | `.\.venv\Scripts\python module1_call_cost\exercise.py` | checks your code | free |
| **Fake** | `.\.venv\Scripts\python module1_call_cost\exercise.py fake` | runs the module's report with a *pretend* Claude | free |
| **Live** | `.\.venv\Scripts\python module1_call_cost\exercise.py live` | the same with the real Claude (Modules 1-4) | cents |

**About the pretend numbers:** `SimClaude` bills tokens the way the API does (input, output with thinking by
effort, cache writes and reads with the 512-token minimum and 5-minute lifetime) and takes time on a fake clock,
so every run gives the same numbers. Its sizes and speeds are made up: trust the *patterns*, and measure real
numbers in live mode. `obs_library.py` holds ready-made versions of the modules; treat it like a solution.

---

## Progress tracker

- [ ] Module 1: I can price any call from its usage
- [ ] Module 2: I can see every step of a run on a timeline
- [ ] Module 3: I know the cost per completed task, and the p95
- [ ] Module 4: I know where the time goes
- [ ] Module 5: I found the loop and fixed it with a one-call replay
- [ ] Module 6: I found the cache-breaker
- [ ] Module 7: the router keeps every answer right at a fraction of the cost
- [ ] Module 8: my alerts caught both incidents
- [ ] Final challenge: 5x cheaper, with the optimization log to prove it
