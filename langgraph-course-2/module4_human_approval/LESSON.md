# Module 4: Human in the loop (15 min)

## Some actions need a "yes" first

Looking up a price is harmless. **Placing an order, sending an email or deleting a file is
not.** Good agents pause and ask a person before doing anything that can't be undone.

LangGraph has this built in: **`interrupt()`**.

```
START ──► [ agent ] ──► [ tools ] ──── place_order? ──► ⏸ PAUSE: "Approve? (yes/no)"
                                                                │
                              person answers "yes" / "no" ──────┘
                                                                ▼
                                                     tools continues from there
```

## How `interrupt()` works

```python
from langgraph.types import interrupt, Command

def tools(state):
    ...
    answer = interrupt("Claude wants to order 2 x coffee. Approve? (yes/no)")
    if answer == "yes":
        ...run the tool...
    else:
        ...tell Claude the person said no...
```

1. When the node reaches `interrupt(...)`, **the graph stops** and saves everything
   (that's why it **needs a checkpointer** and a `thread_id`).
2. `graph.invoke(...)` returns early. The result has a special key `"__interrupt__"` holding
   your question:
   ```python
   result = graph.invoke(user_input, config)
   result["__interrupt__"][0].value     # "Claude wants to order 2 x coffee. Approve? (yes/no)"
   ```
3. You ask the person, then **resume** the graph with their answer:
   ```python
   result = graph.invoke(Command(resume="yes"), config)   # same config = same thread
   ```
4. Inside the node, `interrupt(...)` now **returns `"yes"`**, and the node carries on.

There may be more than one approval in a turn (Claude might order twice), so handling it is a
`while` loop:

```python
result = graph.invoke(user_input, config)
while "__interrupt__" in result:
    question = result["__interrupt__"][0].value
    answer = input(question + " ")
    result = graph.invoke(Command(resume=answer), config)
```

## ⚠️ The one gotcha: the node starts over

When you resume, LangGraph **runs the paused node again from its first line**. The second time,
`interrupt()` returns the answer instead of pausing. So **any code above `interrupt()` runs
twice**. Keep risky actions (like actually placing the order) **after** the `interrupt()`, never
before it.

## Telling Claude "no"

If the person declines, still send a `tool_result` for that request, or Claude would be left
waiting for an answer to its request. Just say it didn't happen:

```python
{"type": "tool_result", "tool_use_id": block["id"],
 "content": "The customer declined this order. Do not place it.", "is_error": True}
```

`"is_error": True` tells Claude the tool didn't succeed, so it can tell the person and move on.

---

## ✏️ Your task

The shop from Module 3 now has a third tool, `place_order`. The agent, router and tool
descriptions are done for you. Your job, in [exercise.py](exercise.py):

1. Make `tools` ask for approval before `place_order`.
2. Give the graph a checkpointer (interrupts need one).
3. Write `chat_turn()`, which handles the pause/resume `while` loop.

```powershell
.\.venv\Scripts\python module4_human_approval\exercise.py          # self-check
.\.venv\Scripts\python module4_human_approval\exercise.py fake     # chat with a free pretend Claude
.\.venv\Scripts\python module4_human_approval\exercise.py live     # chat with the real Claude (needs an API key)
```

Live, try *"Please order 2 coffees"*, answer `yes`; then order something else and answer `no`.

**Bonus 4:** only ask for approval when the order costs more than $10 (use `get_price` inside
`tools` to work out the total first). Small orders go through without asking.
