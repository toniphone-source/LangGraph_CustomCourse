# Module 3: Cost per task (25 min)

A trace tells you about one run. A customer asks about **all of them**: *What does a question cost? Which
kind of question is expensive? What do we pay for the ones that went wrong?* For that, turn every trace into
**one row** and keep the rows.

```
trace ──summarize_run──► {"task_id": "two-parts-1", "type": "complex", "ok": true, "cost": 0.0107,
                          "input_tokens": 1500, "output_tokens": 300, "llm_calls": 2, "tool_calls": 2,
                          "errors": 0, "seconds": 5.51, ...}
                               │
                    logs/runs.jsonl   one JSON line per task: easy to append, easy to read back
```

## Tasks, not calls

One question can mean several Claude calls and tools. Users and budgets think in **tasks** (one question,
one ticket, one document), so roll everything up to the task.

## Averages hide the expensive tail

Questions with two parts cost about twice as much as simple ones. Look at more than the average:

- **p50** (the median): the typical task.
- **p95**: the expensive tail. One task in twenty costs at least this much, and the tail is often where most
  of the money goes. Percentiles need data: about 100 tasks to read a p95 with any confidence, and about
  1,000 for a p99.

**Nearest-rank percentile:** sort the values; p95 is the value at position `ceil(0.95 × n)` (counting from 1).

## Cost per *completed* task

The number that matters isn't cost per call, or even per task. It's **cost per task that succeeded**:

```
cost per completed task = total cost of ALL tasks / number of tasks that succeeded
```

A failed task still costs money, and someone has to redo it. A cheap setup that fails often can be the
expensive one. That's why the eval (Course 7) is part of cost work: without a pass/fail signal, you can't
compute the number that matters.

## Budgets

Once you have rows, flag the tasks over a limit: twice the median, say. Those are the first ones to open in
the trace viewer.

---

## ✏️ Your task

In [exercise.py](exercise.py): `summarize_run`, `percentile`, `group_by`, `cost_report`,
`cost_per_completed` and `over_budget`.

```powershell
.\.venv\Scripts\python module3_cost_per_task\exercise.py          # self-check (free)
.\.venv\Scripts\python module3_cost_per_task\exercise.py fake     # the report, free
```

Fake mode runs the 10 eval questions, writes `logs/module3_runs.jsonl` (open it: one task per line), and
prints the report per task type and the over-budget tasks.

**Bonus 3:** add a `"customer"` field to each row (pretend there are three customers) and report the cost per
customer. Real deployments bill or budget per customer, team or feature.
