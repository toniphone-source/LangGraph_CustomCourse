# Module 7: Cutting cost 2, effort, output, model and batch (30 min)

The levers in this module can make answers **worse**. So the rule changes: **every change is measured on the
eval, one at a time,** and kept only if quality holds.

```
config ──run_eval──► 10 tasks ──scorecard──► pass rate · cost per COMPLETED task · p95 seconds · output tokens
```

## Effort: how much Claude thinks

`output_config={"effort": "low" | "medium" | "high" | ...}` controls how much Claude thinks before it answers
(Opus 5.5's default is `medium`). Thinking is billed as output, so effort moves cost **and** time. Published
measurements show different curves for different work: on research-style questions, lower effort lost very
little; on long coding tasks, every step down cost a few points of pass rate. **The curve is yours to measure,
on your workload.** In this course the pretend Claude makes effort a big lever; a real workload may be flatter
or steeper.

## Output: say the shape you want

"Answer in at most two sentences" in the system prompt removes the pleasantries. Fewer output tokens: cheaper
and faster. Note that `max_tokens` is **not** this lever: Claude doesn't see it, and hitting it just cuts the
answer off mid-sentence.

## Model: the right size for each question

Haiku 5.5 costs 1/40 of Opus 5.5 per token. In this course, it answers simple questions well, but misses the
second part of a two-part question. So don't choose one model: **route**. Simple questions go to Haiku,
questions with several parts to Sonnet. The router here is a few lines of rules; in production it can be a
small classifier. Its own mistakes and cost count too.

The order matters: **sweep effort before you change the model**, and change the model last. A cheaper model
is the riskiest change, and it needs the eval most.

## Batch: half price when nobody is waiting

The Message Batches API runs requests within 24 hours at **50% off every token**. That's no good for a customer
in a chat, but right for nightly reports, eval runs and backfills. Batch requests are single calls (no tool loop
inside), so it fits some jobs better than others.

## The rule

```python
best(results, min_pass=1.0)   # the cheapest config per COMPLETED task among those that keep every answer right
```

"Haiku for everything" is the cheapest per task, and even per completed task. But 3 customers in 10 get
half an answer. The quality bar comes first; only then the price.

---

## ✏️ Your task

In [exercise.py](exercise.py): `is_complex`, `route_model`, the routed config, `sweep`, `best` and
`nightly_cost`.

```powershell
.\.venv\Scripts\python module7_tradeoffs\exercise.py          # self-check (free)
.\.venv\Scripts\python module7_tradeoffs\exercise.py fake     # the sweep table, free
```

**Bonus 7:** "re-run failures at a higher effort": run everything at `low` effort, and only the tasks that fail
the eval again at `medium`. Compare the total cost with running everything at `medium`.
