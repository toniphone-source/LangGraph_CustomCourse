# Module 1: Your first graph (10 min)

## The 5 steps to build *any* LangGraph app

1. **Define the State:** a `TypedDict` listing the data that flows through the graph.
2. **Write the nodes:** plain functions: `state in → small dict of changes out`.
3. **Create a builder:** `builder = StateGraph(State)`.
4. **Add nodes and edges:** tell LangGraph what the steps are and in what order they run.
5. **Compile and run:** `graph = builder.compile()` then `graph.invoke({...starting state...})`.

## Example: a text cleaner

Goal: take messy text → clean it up → count its words.

```
START ──► [ clean ] ──► [ count ] ──► END
```

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# 1. State
class State(TypedDict):
    text: str
    word_count: int

# 2. Nodes
def clean(state: State) -> dict:
    cleaned = state["text"].strip().lower()
    return {"text": cleaned}                 # only what changed

def count(state: State) -> dict:
    return {"word_count": len(state["text"].split())}

# 3. Builder
builder = StateGraph(State)

# 4. Nodes + edges
builder.add_node("clean", clean)     # "name of the step", function to run
builder.add_node("count", count)
builder.add_edge(START, "clean")     # where to begin
builder.add_edge("clean", "count")   # clean, then count
builder.add_edge("count", END)       # then stop

# 5. Compile + run
graph = builder.compile()
result = graph.invoke({"text": "   Hello LangGraph WORLD  "})
print(result)
# {'text': 'hello langgraph world', 'word_count': 3}
```

### What happened, step by step

| Step | State before | Node returned | State after |
|---|---|---|---|
| clean | `{"text": "   Hello LangGraph WORLD  "}` | `{"text": "hello langgraph world"}` | text replaced |
| count | `{"text": "hello langgraph world"}` | `{"word_count": 3}` | word_count added |

`START` and `END` are special built-in markers. They are not functions you write.

## See your graph as a picture

```python
print(graph.get_graph().draw_mermaid())
```

Copy the output into <https://mermaid.live> to see your flowchart drawn.

## Common mistakes

- **Forgetting `add_edge(START, ...)`** → error: the graph doesn't know where to begin.
- **Node returns the whole state with typos** → keys that aren't in your `State` cause errors.
  Return only the keys you changed.
- **Calling the function yourself**: write `add_node("clean", clean)`, **not** `clean()`.
  You pass the function; LangGraph calls it.

---

## ✏️ Your task

Build a **greeter** graph in [exercise.py](exercise.py):

```
START ──► [ make_greeting ] ──► [ shout ] ──► END
```

Run it with:

```powershell
.\.venv\Scripts\python module1_first_graph\exercise.py
```

**Bonus 1:** print the Mermaid diagram of your graph and view it on mermaid.live.
