# Module 8: Monitoring and alerts (25 min)

Optimizing once isn't enough. A week later someone deploys a "small" prompt change, and the cost triples with
nobody noticing until the invoice arrives. **Monitoring** is your Module 3 rows, every day, with rules that
tell you when something changed.

```
logs/week.jsonl ──daily()──► per day: tasks · cost · cost per task · failure rate · p95 seconds · cache hit rate
                                 │
                                 └──alerts()──► each day vs the MEDIAN of the days before it
```

## The four signals

| Signal | Catches |
|---|---|
| cost per task | a prompt or model change, a broken cache, longer conversations |
| p95 latency | a slow tool, loops and retries, a provider having a bad day |
| failure rate | bugs, bad inputs, broken tools |
| cache hit rate | the silent cache-breaker from Module 6, *before* it shows up as cost |

Watch **per task**, not totals. Total cost goes up when traffic goes up, and that's good news. Cost *per task*
going up is the problem.

## Compare with normal, not with a fixed number

A fixed rule ("alert above $0.005 per task") is wrong the day traffic changes. Compare each day with the
**median of the days before it**: the median isn't pulled up by one bad day, so yesterday's incident doesn't
hide today's. Fire when a metric moves past a factor (1.5x the usual cost or latency), or past an absolute
line for things that should be near zero (failures above 5%).

## This week's incidents

- **Day 22:** a deploy put the current time back into the system prompt. Cost per task is 3x, and the
  cache hit rate falls from 90% to 0%. The hit rate alert names the cause; the cost alert alone wouldn't.
- **Day 23:** a new web form sends `#1042`, and the order system got slow. Failures and p95 latency jump,
  and Module 5's investigation finds why.

## A dashboard

`render_dashboard()` (done for you) writes `logs/dashboard.html`: one bar chart per signal, and the alerts on
top. Open it in Chrome. Real setups push the same rows to a tool that does this for you, with notifications
by email or chat.

---

## ✏️ Your task

In [exercise.py](exercise.py): `load_runs`, `daily` and `alerts`.

```powershell
.\.venv\Scripts\python module8_monitoring\exercise.py          # self-check (free)
.\.venv\Scripts\python module8_monitoring\exercise.py fake     # the table, the alerts and the dashboard, free
```

**Bonus 8:** add a "budget" alert for the **month**: given a monthly budget, project the month's cost from the
average daily cost so far, and alert when the projection is over the budget.
