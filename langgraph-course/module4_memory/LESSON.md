# Module 4: Memory (10 min)

This module has two parts:

- **A. Reducers:** how a node can *add to* a value instead of *replacing* it.
- **B. Checkpointer:** how a graph *remembers* its state between separate `invoke` calls.

Together they're what makes a chatbot remember your conversation.

---

## A. Reducers: replace vs. add

So far, when a node returned `{"log": "..."}`, the new value **replaced** the old one.
That's why in Module 3 you had to write `state["log"] + "..."` yourself.

For lists, you usually want to **append** instead. You tell LangGraph that with a
**reducer**, using `Annotated`:

```python
import operator
from typing import Annotated, TypedDict

class State(TypedDict):
    title: str                                # normal: new value REPLACES old
    steps: Annotated[list[str], operator.add] # reducer: new value is ADDED to old
```

Read `Annotated[list[str], operator.add]` as: *"a list of strings; when a node returns a
new value, combine it with the old one using `+`."*

```python
def step_one(state):
    return {"steps": ["washed hands"]}     # returns a list with ONE item

def step_two(state):
    return {"steps": ["cut vegetables"]}   # only the NEW item, not the whole list

# after both run: steps == ["washed hands", "cut vegetables"]
```

> ⚠️ Return a **list** (`["milk"]`), not a string (`"milk"`). `[] + "milk"` crashes, because
> `+` can't add a string to a list.

---

## B. Checkpointer: memory between runs

Normally each `graph.invoke(...)` starts from zero. A **checkpointer** saves the state after
every run, so the next run continues where the last one stopped.

Two changes:

```python
from langgraph.checkpoint.memory import InMemorySaver

graph = builder.compile(checkpointer=InMemorySaver())     # 1. add a checkpointer

config = {"configurable": {"thread_id": "conversation-1"}}
graph.invoke({...}, config)                               # 2. pass a thread_id every time
```

A **thread** is one separate conversation. Same `thread_id` = same memory.
Different `thread_id` = a fresh start. (Like separate chats in an app.)

### Full example: a visit counter

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    visits: Annotated[int, operator.add]    # reducers work on numbers too: old + new

def visit(state: State) -> dict:
    return {"visits": 1}                    # "add 1"

builder = StateGraph(State)
builder.add_node("visit", visit)
builder.add_edge(START, "visit")
builder.add_edge("visit", END)
graph = builder.compile(checkpointer=InMemorySaver())

ana = {"configurable": {"thread_id": "ana"}}
ben = {"configurable": {"thread_id": "ben"}}

print(graph.invoke({}, ana))   # {'visits': 1}
print(graph.invoke({}, ana))   # {'visits': 2}   ← remembered!
print(graph.invoke({}, ben))   # {'visits': 1}   ← different thread, fresh start
print(graph.invoke({}, ana))   # {'visits': 3}

print(graph.get_state(ana).values)   # look at saved state without running: {'visits': 3}
```

`InMemorySaver` keeps memory only while the program runs. Real apps use a database-backed
checkpointer (e.g. SQLite or Postgres). The code is the same, only that one line changes.

---

## ✏️ Your task

Build a **shopping list bot** in [exercise.py](exercise.py) that understands these commands:

| Command | Reply |
|---|---|
| `add milk` | `Added milk` |
| `show` | `Your list: milk, eggs` (or `Your list is empty`) |
| anything else | `Sorry, I only understand 'add <item>' and 'show'` |

The list must be **remembered** between invokes, separately for each thread.

Run it with:

```powershell
.\.venv\Scripts\python module4_memory\exercise.py
```

**Bonus 4:** add a `count` command that replies `You have 2 items`.
