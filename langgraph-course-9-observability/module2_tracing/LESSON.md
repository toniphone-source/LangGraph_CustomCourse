# Module 2: Tracing a run (30 min)

When an agent is slow, expensive or wrong, the first question is always **"what did it actually do?"**
Printing the final answer doesn't tell you. A **trace** does: every step of one run, with timings, tokens
and costs, as a tree.

```
run:run                       |########################################|   5.51s
  node:agent                  |##########                              |   1.45s
    llm:claude-opus-5-5       |##########                              |   1.45s $0.0038
  node:tools                  |          ####                          |   0.55s
    tool:lookup_order         |          ###                           |   0.35s
    tool:get_policy           |             #                          |   0.20s
  node:agent                  |              ##########################|   3.52s
    llm:claude-opus-5-5       |              ##########################|   3.52s $0.0069
```

## Spans

A **span** is one timed piece of work:

```python
{"id": 3, "parent": 2, "name": "claude-opus-5-5", "kind": "llm",
 "start": 1000.0, "end": 1001.45, "attrs": {"input_tokens": 701, "output_tokens": 45, "cost": 0.0037, ...}}
```

`parent` makes the tree. The trick is a **stack** of the spans that are open right now: a new span's parent is
whatever is on top of the stack. Open the run span, then a node span inside it, then an llm span inside
that, and the tree builds itself.

## Instrument at the boundaries

You don't need to touch the agent's code. You wrap the three kinds of boundary:

| Boundary | How | What the span records |
|---|---|---|
| graph nodes | `traced_node(name, fn)` | which step ran, how long, errors |
| Claude calls | `TracedClient(client)`, a client that wraps the real one | model, the four meters, cost, stop reason |
| tools | `traced_tool(name, fn)` | arguments, ok or error, result size |

A **wrapper** is a function that takes a function and returns a new one that does the same job, plus
something extra:

```python
def traced_tool(name, fn):
    def wrapper(**args):
        span = start_span(name, "tool", args=args)
        ...result = fn(**args)...
        end_span(span, ok=True, chars=len(str(result)))
        return result
    return wrapper
```

The support agent accepts `wrap_node=` and `wrap_tool=` hooks, and a wrapped client looks exactly like a
normal one, so the agent never knows it's being watched.

**Always end the span**, even when the work fails (`try` / `finally`), and **raise the error again**: tracing
must never change what the program does.

## In production

The same idea, at scale, is **OpenTelemetry**: a standard for spans that tools like Langfuse, LangSmith,
Datadog or Honeycomb can store and draw. The Anthropic SDK can emit OpenTelemetry spans for its API calls
(a beta feature at the time of writing). What you build here is the same model by hand, so you know what
those tools are showing you.

---

## ✏️ Your task

In [exercise.py](exercise.py): `start_span`, `end_span`, the two wrappers, `TracedClient.create` and
`run_traced`. The `timeline()` printer is ready-made.

```powershell
.\.venv\Scripts\python module2_tracing\exercise.py          # self-check (free)
.\.venv\Scripts\python module2_tracing\exercise.py fake     # three timelines, free
```

The third timeline in fake mode looks wrong on purpose: the same tool five times in a row. Keep it in mind:
Module 5 debugs it.

**Bonus 2:** give every span a `trace_id` (the same for all spans of one run), so spans from many runs can
be stored together and still be grouped by run.
