# Module 2: Decisions with conditional edges (15 min)

## From `if/else` to a graph

In normal Python you'd write:

```python
if temperature > 25:
    advice = "Wear shorts"
else:
    advice = "Take a jacket"
```

In LangGraph, each branch becomes its own **node**, and the `if/else` becomes a
**router function** attached with `add_conditional_edges`:

```
                        ┌──► [ hot ]  ──┐
START ──► [ measure ] ──┤               ├──► END
                        └──► [ cold ] ──┘
```

## Router functions: the one new idea

A **router** is a small function that:
- receives the state,
- **returns the name of the next node** (a string),
- **does not change the state** (that's the nodes' job).

```python
def route(state):
    if state["temperature"] > 25:
        return "hot"       # go to the node named "hot"
    else:
        return "cold"      # go to the node named "cold"
```

## Full example

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    temperature: int
    advice: str

def measure(state: State) -> dict:
    print(f"It is {state['temperature']} degrees")
    return {}                                  # changes nothing; that's allowed

def hot(state: State) -> dict:
    return {"advice": "Wear shorts"}

def cold(state: State) -> dict:
    return {"advice": "Take a jacket"}

def route(state: State) -> str:                # the router
    if state["temperature"] > 25:
        return "hot"
    return "cold"

builder = StateGraph(State)
builder.add_node("measure", measure)
builder.add_node("hot", hot)
builder.add_node("cold", cold)

builder.add_edge(START, "measure")
builder.add_conditional_edges("measure", route)   # ← after "measure", ask route() where to go
builder.add_edge("hot", END)
builder.add_edge("cold", END)

graph = builder.compile()
print(graph.invoke({"temperature": 30}))   # {'temperature': 30, 'advice': 'Wear shorts'}
print(graph.invoke({"temperature": 10}))   # {'temperature': 10, 'advice': 'Take a jacket'}
```

Notice: there is **no** `add_edge("measure", ...)`. The conditional edge replaces it.

## Debugging tool: watch the path the graph took

`invoke` only gives you the final state. `stream` shows you each step as it happens:

```python
for step in graph.stream({"temperature": 30}, stream_mode="updates"):
    print(step)
# It is 30 degrees                  ← printed by the measure node itself
# {'measure': None}                 ← measure returned nothing to change
# {'hot': {'advice': 'Wear shorts'}}
```

Each line is `{node_name: what_it_returned}`. Use this whenever your graph does something
surprising.

## Drawing a graph that has a router

If you print the diagram (`graph.get_graph().draw_mermaid()`) of this graph, the arrows out of
`measure` will be **missing**. LangGraph doesn't run your router while drawing, so it can't know
where the router might go. Tell it in the router's return type with `Literal`:

```python
from typing import Literal

def route(state: State) -> Literal["hot", "cold"]:   # "returns only one of these exact strings"
    ...
```

The graph runs the same either way. `Literal` only makes the drawing correct. In the diagram,
dotted arrows (`-.->`) are the router's possible choices.

## Why this matters for AI agents

In a real agent, the router is where the AI decides: *"Should I search the web, call a
calculator, or answer directly?"* You just learned the mechanism behind that decision.

---

## ✏️ Your task

Build a **customer support router** in [exercise.py](exercise.py):

```
                         ┌──► [ billing ] ──┐
START ──► [ classify ] ──┼──► [ tech ]    ──┼──► END
                         └──► [ general ] ──┘
```

- `classify` reads the customer's message and decides the department.
- The router sends the message to the right department node.
- Each department node writes a reply.

Run it with:

```powershell
.\.venv\Scripts\python module2_decisions\exercise.py
```

**Bonus 2:** add a 4th department, `"sales"`, for messages containing `"price"` or `"buy"`.
