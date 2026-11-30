# Module 5: Debugging an execution (30 min)

A customer writes: *"Where is my order #1042?"* The agent spends 6 Claude calls and never answers. With
plain prints you'd be guessing. With traces and checkpoints, you investigate.

## Step 1: read the trace

Two questions find most bugs:

- **Is anything repeating?** The same tool with the same arguments, again and again, is a **loop**.
  `find_loops()` counts identical calls: `lookup_order({"order_id": "#1042"}) x5`.
- **What failed first?** Later errors are often consequences. `first_error()` finds the first span with an
  error: `tool:lookup_order: ValueError: Invalid input.` at 1.36 s.

The cause: the order tool only accepts digits; the customer typed `#`. The tool's message, "Invalid input.",
gives Claude nothing to work with, so Claude tries the same call again. **Error messages are part of your
agent's behavior**: "Order ids are digits only, like 1042" would have fixed it on the second try.

## Step 2: read the history

With a checkpointer, LangGraph saves the state after every step. `agent.get_state_history(config)` gives you
every saved checkpoint, newest first: its step number, which node runs **next**, and the full state (all
messages) at that moment.

```
step -1: next ['__start__'] | (no messages)
step 0:  next ['agent']     | user: Where is my order #1042?
step 1:  next ['tools']     | assistant: tool_use lookup_order({"order_id": "#1042"})
step 2:  next ['agent']     | user: ERROR result 'ValueError: Invalid input.'
...
```

That's the run as a story you can read, at every step. (LangGraph Studio and LangSmith show the same
history in a UI.)

## Step 3: fix, then replay from the broken step

Fix the tool: accept `#1042`, and give a helpful error for ids that really don't exist.

Then you don't have to run the whole thing again. Pick the checkpoint saved right **before** the first tool
call (`next == ("tools",)`) and continue from there:

```python
agent.invoke(None, snapshot.config)      # None = no new input; the config points at that checkpoint
```

LangGraph runs from that checkpoint with the fixed tool. The Claude call before it isn't repeated (or paid
for), and the old run stays in the history as its own branch. For an agent that took 20 expensive steps to
reach a bug, that's the difference between testing a fix in one call and paying for 20 again.

## The step budget saved you

The loop stopped only because `max_steps` (Course 6) ended it after 6 calls. Without a budget, this bug would
run until something else broke. A budget turns a bug into a **cheap** bug.

---

## ✏️ Your task

In [exercise.py](exercise.py): `find_loops`, `first_error`, `story`, `lookup_order_fixed` and
`replay_from_first_tools`.

```powershell
.\.venv\Scripts\python module5_debugging\exercise.py          # self-check (free)
.\.venv\Scripts\python module5_debugging\exercise.py fake     # the whole investigation, free
```

**Bonus 5:** try the other fix. Keep the old `lookup_order`, but change only its error message to say order
ids are digits only. Run the broken question again: how many Claude calls does it take now?
