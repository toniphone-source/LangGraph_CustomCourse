# Module 3: Loops (15 min)

## From `while` to a graph

You already know this:

```python
n = 3
while n > 0:
    print(n)
    n = n - 1
print("Liftoff!")
```

In LangGraph, a loop is just a **conditional edge that points back** to an earlier node:

```
                ┌──────────┐
                ▼          │ n > 0
START ──► [ countdown ] ───┤
                           │ n == 0
                           └──► [ liftoff ] ──► END
```

The router plays the role of the `while` condition: *"keep going, or stop?"*

## Full example

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    n: int
    log: str

def countdown(state: State) -> dict:
    return {"n": state["n"] - 1, "log": state["log"] + f"{state['n']}... "}

def liftoff(state: State) -> dict:
    return {"log": state["log"] + "Liftoff!"}

def keep_going(state: State) -> str:     # the "while" condition
    if state["n"] > 0:
        return "countdown"               # loop back
    return "liftoff"                     # exit the loop

builder = StateGraph(State)
builder.add_node("countdown", countdown)
builder.add_node("liftoff", liftoff)
builder.add_edge(START, "countdown")
builder.add_conditional_edges("countdown", keep_going)
builder.add_edge("liftoff", END)

graph = builder.compile()
print(graph.invoke({"n": 3, "log": ""}))
# {'n': 0, 'log': '3... 2... 1... Liftoff!'}
```

## ⚠️ Infinite loops and the safety limit

With a `while` loop, if the condition never becomes `False`, your program hangs forever.
LangGraph protects you with a **recursion limit**: the maximum number of steps a single run
may take. When it's reached, LangGraph stops with a `GraphRecursionError`.

The built-in limit is very high (about 10,000 steps), so **set your own** whenever you have a loop:

```python
graph.invoke({"n": 3, "log": ""}, {"recursion_limit": 20})
```

**Best practice:** don't rely only on the safety limit. Put a **max attempts counter in your
state** and check it in the router. That way your graph ends *gracefully* ("I gave up after
5 tries") instead of crashing. This is exactly what you'll do in the exercise.

## Why this matters for AI agents

An AI agent is a loop: *think → use a tool → look at the result → think again → … → answer.*
The router decides "am I done yet?" Same mechanism as this countdown.

---

## ✏️ Your task

Build a **number guessing robot** in [exercise.py](exercise.py). The robot guesses a secret
number between 1 and 100 using the smartest strategy: always guess the middle of the
remaining range, then cut the range in half.

```
              ┌──────────┐ not found yet, attempts left
              ▼          │
START ──► [ guess ] ─────┼──► [ celebrate ] ──► END     (found it)
                         └──► [ give_up ]   ──► END     (out of attempts)
```

Example with secret = 37, range 1–100:

| Attempt | low | high | guess (middle) | result |
|---|---|---|---|---|
| 1 | 1 | 100 | 50 | too high → high becomes 49 |
| 2 | 1 | 49 | 25 | too low → low becomes 26 |
| 3 | 26 | 49 | 37 | 🎉 found! |

Run it with:

```powershell
.\.venv\Scripts\python module3_loops\exercise.py
```

**Bonus 3:** add a `history: str` field to the state and make `guess` append each guess to it,
like the `log` in the countdown example. Print it at the end.
