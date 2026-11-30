# Module 4: Comparing versions with an eval graph (25 min)

You changed the prompt. Is the new version better? **Run both on the same suite, several times, and
compare case by case.** You'll build that as a LangGraph graph, with a new tool: `Send`, which runs a node
many times **in parallel**.

```
                    ┌─Send─► run_case (v1, price-latte, trial 0) ─┐
START ──fan_out─────┼─Send─► run_case (v1, price-latte, trial 1) ─┼──► report ──► END
                    │   ... version × case × trial (48 runs) ...  │
                    └─Send─► run_case (v2, scope-weather, trial 2)┘
```

## `Send`: map, then reduce

A function on a conditional edge normally returns the *name* of the next node. If it returns a **list of
`Send("node", task)`**, LangGraph runs that node once per `Send`, all in the same step, and each run gets
its own small `task` dict as input instead of the whole state:

```python
def fan_out(state):
    return [Send("run_case", {"case": c, "version": name, "prompt": p, "trial": t})
            for name, p in state["versions"].items() for c in state["cases"] for t in range(state["trials"])]

builder.add_conditional_edges(START, fan_out, ["run_case"])
```

Each `run_case` returns `{"results": [one result]}`, and the `operator.add` reducer collects all 48.
Then `report` runs once, with everything. That's **map-reduce**, the same pattern as the agent team in
Course 3, but here the parallel runs are eval runs.

## Several trials: models aren't deterministic

Module 1 showed it: one seed scores 70%, another 100%. Run each case **k times** (here 3) and look at:

- **pass rate**: passed runs / all runs. The average.
- **pass^k** (`pass_all`): cases that passed in **every** trial. That's what a customer sees: if 1 run in 3
  fails, a customer will meet that failure.
- **flaky** cases: passed sometimes. Usually a sign the prompt leaves something to chance.

## Regressions, not only averages

A new version can raise the average **and** break something that used to work. Compare per case:
**improvements** (better than baseline) and **regressions** (worse). The **gate** is the rule for
shipping: no drop in pass rate and no regressions. In a real team this runs in CI, and a red gate blocks
the release.

---

## ✏️ Your task

In [exercise.py](exercise.py): `fan_out`, `run_case`, `make_report`, `gate` and `build_graph`. Grading
(answer graders + trajectory checks + judge) is ready-made in `grade_run`.

```powershell
.\.venv\Scripts\python module4_compare\exercise.py          # self-check (free)
.\.venv\Scripts\python module4_compare\exercise.py fake     # v1 vs v2 over evals/suite.jsonl, free
```

The table shows each trial as `+` or `-`. Find the flaky v1 cases, and why v2 fixes them.

**Bonus 4:** add a third version to `versions` (for example v2 without the refund rule) and extend the
report to compare every version with the baseline.
