# Module 4: Where the time goes (25 min)

"It's slow" is not something you can fix. "70% of the time is Claude writing, and the order tool takes
0.35 s" is. Split each run's time by where it went.

```
total = time in Claude (llm spans) + time in tools (tool spans) + other (your code, the network, waiting)
```

## Count overlapping time once

Two tools that run side by side for 0.35 s and 0.20 s take 0.35 s of clock time, not 0.55 s. So "time in
tools" is the time *covered* by tool spans: the union of their intervals. That's `covered_seconds()`, the
same problem as merging overlapping meetings in a calendar.

## The four timings of a model call

- **Time to first token (TTFT)**: from sending the request to the first token arriving. A fixed floor, plus
  the time to read the part of the prompt that isn't cached.
- **Time to first visible output**: when thinking comes first, the first *text* arrives only after the
  thinking is done, however the thinking is displayed.
- **Output speed**: tokens per second while it writes. More output tokens (thinking included) means more time.
- **Time to finish**: for an agent, the wait that matters is the whole task, every call in the loop plus the
  tools in between.

So the levers that cut cost often cut time too: **fewer calls, fewer output tokens** (lower effort, shorter
answers), **a cached prompt** (faster to read). **Streaming** doesn't make the task shorter, but it makes the
wait *feel* shorter when a person watches the answer arrive.

## p50 and p95 respond to different fixes

- **p50** (typical) moves with round trips and tokens: fewer calls, less output.
- **p95** (the slow tail) usually has a specific cause: a task that does much more work, a slow tool, a retry,
  a loop. Find out why the slow tasks are slow before you change anything.

## Parallel tools

When Claude asks for two read-only tools in one message, nothing forces you to run them one after the other.
`parallel_saving()` measures what side by side would save: for each tools step, the sum of its tool times
minus the longest one. Only do it for tools with **no side effects**: two lookups yes, "charge the card" and
"send the receipt" no.

---

## ✏️ Your task

In [exercise.py](exercise.py): `children`, `covered_seconds`, `breakdown`, `slowest`, `parallel_saving` and
`latency_by_type`.

```powershell
.\.venv\Scripts\python module4_latency\exercise.py          # self-check (free)
.\.venv\Scripts\python module4_latency\exercise.py fake     # the latency report, free
```

Fake mode runs the eval twice, tools one after another and then side by side (the `parallel_tools` setting
of the agent), and prints where the time went and p50/p95 per task type.

**Bonus 4:** in live mode, measure the real time to first token with streaming
(`client.beta.messages.stream(...)` and the time of the first event) and add it to the llm span.
