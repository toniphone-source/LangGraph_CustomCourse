# Module 1: The agent loop, with a budget (20 min)

A **harness** is all the code around the model: the loop that calls Claude, runs its tools, and decides when
to stop. Claude Code is a harness. So is the agent you built in Course 2. This course turns that agent into
something you could hand to a customer: it stops when it should, keeps track of what it costs, and never
loops forever.

```
                 ┌───────────────────┐
                 ▼                   │
START ──► [ agent ] ──(tool_use, steps < MAX_STEPS)──► [ tools ]
              │
              ├──(tool_use, steps = MAX_STEPS)──► [ budget ] ──► END
              └──(no tool_use)──► END
```

## Why a budget?

Claude decides how many tools to call. Usually that's 1–3. But a confusing question, a tool that keeps
failing, or a prompt injection can make it call tools again and again, and **every call costs money**. A
harness puts a hard limit on that. Ours counts Claude calls in `state["steps"]`:

```python
class State(TypedDict):
    messages: Annotated[list, operator.add]
    steps: int                                   # Claude calls made for this question
    input_tokens: Annotated[int, operator.add]   # running totals
    output_tokens: Annotated[int, operator.add]
    stop: str                                    # why the run ended
```

`steps` has **no reducer**, so the node returns the new value (`state["steps"] + 1`). The token fields
**have** `operator.add`, so the node returns only the tokens of *this* call and LangGraph adds them up.
Each run starts with `{"messages": [...], "steps": 0}`.

## The budget still has to answer every tool call

When the budget runs out, Claude has just asked for a tool. The API has a strict rule: **every `tool_use`
must be followed by a `tool_result`**. If one is missing, the next request fails. So the `budget` node
doesn't just stop. It answers each pending call without running it:

```python
{"type": "tool_result", "tool_use_id": "toolu_9", "is_error": True,
 "content": "Not run: the step budget (5 Claude calls) ran out."}
```

## Why did it stop? `stop_reason`

Every response says why Claude stopped writing:

| `response.stop_reason` | Meaning | Our `stop` label |
|---|---|---|
| `"end_turn"` | finished its answer | `"done"` |
| `"tool_use"` | wants tools, the loop continues | `""` |
| `"max_tokens"` | the answer was cut off | `"max_tokens"` |
| `"refusal"` | declined for safety reasons | `"refusal"` |

A harness that ignores `max_tokens` shows users half an answer as if it were complete. Ours records it.

## What does a run cost?

`response.usage` tells you the tokens of each call. Claude Opus 5.5 costs **$4 per million input tokens** and
**$20 per million output tokens** (`PRICE_PER_MTOK` in `course_helpers.py`). Note that **input** grows with
every loop: each call sends the *whole* conversation again, including every tool result so far. Module 4 is
about keeping that under control.

---

## ✏️ Your task

Fill in the 6 TODOs in [exercise.py](exercise.py): `stop_label`, `agent`, `route`, `budget`, `cost_dollars`
and `build_graph`. The `tools` node is done for you (Module 2 makes it robust).

```powershell
.\.venv\Scripts\python module1_agent_loop\exercise.py          # self-check (free)
.\.venv\Scripts\python module1_agent_loop\exercise.py fake     # chat, free pretend Claude
```

In fake mode, type **`list the files forever`**: the pretend Claude never stops asking for tools, and your
budget stops it after 5 calls. Compare the cost line with a normal question like `read menu.md`.

**Bonus 1:** add a second budget: stop when the run has used more than 20,000 input tokens, even if steps
are left. (Hint: `route` can read `state["input_tokens"]` too.)
