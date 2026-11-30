# Final challenge: five times cheaper, not one answer worse (30 min, then homework)

The support agent shipped like this, and the bill is too high:

```python
BASELINE = {"model": OPUS, "effort": "high", "system": timestamped_system,   # the time in the prompt
            "toolset": "fat", "cache": False, "parallel_tools": False}
```

Your job, the one an FDE gets most often: **make it at least 5x cheaper per completed task without getting a
single answer wrong**, and show your work.

## The method

1. **Baseline first.** Measure before you change anything (the self-check does it).
2. **One lever per step.** Each step changes at most two settings, so you know what each saving came from and
   can revert one without touching the others.
3. **Free wins before trade-offs**, in the order the cost guide recommends: fix and turn on the cache, lean
   tools, tools side by side, the shape of the answer; then effort; the model last.
4. **Measure every step on the eval.** A step that loses an answer isn't an optimization: revert it.
5. **Check every number, not just cost:** quality, cost per completed task, p95 latency, cache hit rate.

The self-check measures each of your steps and prints your **optimization log**: the table you'd show a
customer, with what each change bought.

## What "done" means here

- every answer still right (pass rate as good as the baseline),
- cost per completed task at most 1/5 of the baseline,
- the cache working (hit rate at least 50%),
- not slower at p95.

---

## ✏️ Your task

In [exercise.py](exercise.py): `my_router` and your `STEPS`.

```powershell
.\.venv\Scripts\python final_challenge\exercise.py          # self-check (free)
.\.venv\Scripts\python final_challenge\exercise.py fake     # your optimization log, free
```

## Homework ideas

1. **Live baseline.** With an API key, run Module 3 and Module 6 in live mode on a few questions and compare
   real cache numbers with the pretend ones.
2. **Your own agent.** Add `TracedClient` and the wrappers to the Course 6 mini Claude Code, and find its most
   expensive kind of task.
3. **The tail.** Add a few very long questions to the eval and see whether your router still holds. The
   expensive tail is where cheap configs usually break.
4. **Cost in CI.** Combine this with Course 7: the release gate fails if cost per completed task rises more than
   20%, not only when quality drops.
