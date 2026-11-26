# ★ Final challenge: a Claude-powered to-do assistant (10 min to start, then homework)

Remember the Course 1 to-do chatbot? It only understood exact commands like `todo buy coffee`.
Now you'll rebuild it with Claude, so it understands normal sentences:

```
You: hey, remind me to buy milk and also to call mom
Claude: Done! I added "buy milk" and "call mom" to your list.
You: what do I have to do?
Claude: You have 2 to-dos: 1. buy milk, 2. call mom
You: I already bought the milk, take it off
   ⏸ Claude wants to remove #1 'buy milk'. Approve? (yes/no) yes
Claude: Removed "buy milk". Only "call mom" is left.
```

## The graph

The same agent loop as Modules 3 and 4:

```
                 ┌──────────────┐
                 ▼              │
START ──► [ agent ] ──────► [ tools ]   (remove_todo asks for approval)
              │
              └──► END
```

## What's new: tools that change the graph's state

In Module 3 the tools were outside functions. Here the to-do list lives **in the state**:

```python
class State(TypedDict):
    messages: Annotated[list, operator.add]
    todos: list[str]                         # no reducer: tools return the whole new list
```

So the `tools` node does the work itself and returns **both** the tool results and the updated
list:

```python
return {"messages": [{"role": "user", "content": results}], "todos": todos}
```

Because of the checkpointer, the list is remembered between messages, separately per thread.

> **Course 1 rule, now important:** start with a **copy**, `todos = list(state.get("todos", []))`,
> and change the copy. Never change `state["todos"]` directly. When `tools` resumes after an
> approval it runs again from the top (Module 4's gotcha), and because it only ever changed a
> copy, running twice is harmless.

## The tools (exact results the self-check expects)

| Tool | Input | Result text (`content` of the `tool_result`) |
|---|---|---|
| `add_todo` | `task` (string) | `Added: <task>` |
| `list_todos` | (nothing) | `1. buy milk` + newline + `2. call mom` … or `The list is empty.` |
| `remove_todo` | `number` (integer, 1 = first) | `Removed: <task>`, after approval. Declined → `The user declined. Nothing was removed.` with `"is_error": True` |

A tool with no inputs still needs a schema: `{"type": "object", "properties": {}}`.

The approval question for `remove_todo` must mention the task, e.g.
`Claude wants to remove #1 'buy milk'. Approve? (yes/no)`.

## Hints (read these if you get stuck)

- **The functions can't see the list.** It lives in the state, so make your copy in `tools` and
  **pass it in as the first parameter**: `def add_todo(todos, task): ...`, called with
  `TOOL_FUNCTIONS[block["name"]](todos, **block["input"])`.
- **A list passed into a function is not copied.** `.append()`, `.pop()` or `del` inside the
  function change the same list you passed in, so `tools` can then return `"todos": todos`.
- **Removing by position:** `removed = todos.pop(i)` removes the item *and* gives it back
  (handy for `Removed: <task>`); `del todos[i]` just removes it.
- **Counting:** people count from 1, Python from 0. "Remove #1" is index `0`, so use `number - 1`,
  both when removing and when looking up the task for the approval question.
- **`list_todos` is a tool function, not a node:** it takes `todos` and returns text, built with
  `enumerate(todos, start=1)` and `"\n".join(lines)`.
- **Three matching parts per tool:** a function, a description in `TOOLS` (its `name`), and a
  `TOOL_FUNCTIONS` entry with exactly that name.
- **Indentation:** make sure every tool runs, not only the one inside the `remove_todo` `if`.
- **`chat_turn`** is the same as in Module 4: copy it.
- **Exact texts matter:** the self-check compares strings exactly, so `Removed:buy milk` (no space)
  fails. Its `expected` vs `got` lines show the difference.

## Steps

1. Fill in the TODOs in [exercise.py](exercise.py). Reuse your code from Modules 3 and 4.
2. Self-check: `.\.venv\Scripts\python final_challenge\exercise.py`
3. Chat for free with a pretend Claude: `.\.venv\Scripts\python final_challenge\exercise.py fake`.
   It understands simple sentences like *"add buy milk and call mom"*, *"what's on my list?"*
   and *"remove 1"*.
4. Chat with the real Claude (needs an API key): `.\.venv\Scripts\python final_challenge\exercise.py live`

## Stretch goals (bonus 5)

- **a)** `remove_todo` with a number that doesn't exist should return
  `There is no to-do number 7.` (with `"is_error": True`) **without** asking for approval.
- **b)** Add a `rename_todo(number, new_text)` tool.
- **c)** Ask for the user's name at startup and use it as the `thread_id`, so each person gets
  their own list.
- **d)** Draw your graph with Mermaid (Course 1 trick), including `Literal` on the router.

---

## 🎓 What's next

You now know the core of LangGraph: **state, nodes, edges, routers, loops, reducers,
checkpointers, LLM nodes, tools and interrupts**. Ideas for Course 3, when you're ready:

- **Streaming:** show Claude's answer word by word as it's written.
- **Saving to a real database:** SQLite instead of `InMemorySaver`, so memory survives a restart.
- **Multi-agent graphs:** a "router agent" that hands work to specialist agents (subgraphs).
- **A web UI** for your agent.

Tell Claude: *"Start LangGraph Course 3"*.
