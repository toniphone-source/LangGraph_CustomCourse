# Module 0: Python warm-up (5 min)

LangGraph uses three Python features you may not have used much yet. Here they are, quickly.

## 1. Functions that return something

```python
def double(x):
    return x * 2

result = double(5)   # result is 10
```

A function takes input (parameters), does work, and gives back an answer with `return`.
**Every LangGraph node is a function like this.**

## 2. Dictionaries (`dict`)

A dict stores values under names (keys):

```python
person = {"name": "Ana", "age": 30}

print(person["name"])      # Ana
person["age"] = 31         # change a value
```

**The State in LangGraph is a dict.**

## 3. `TypedDict`: a dict with a declared shape

`TypedDict` lets you write down which keys your dict has and what type each one holds.
It doesn't change how the dict works. It's documentation that LangGraph (and VS Code) can read.

```python
from typing import TypedDict

class Person(TypedDict):
    name: str     # text
    age: int      # whole number

p: Person = {"name": "Ana", "age": 30}
```

**In LangGraph you define your State with a `TypedDict`.**

## 4. The key pattern: return only what changed

A LangGraph node does **not** return the whole state. It returns a small dict with **only the
keys it changed**. LangGraph then merges it into the state for you:

```python
state  = {"name": "Ana", "age": 30}
update = {"age": 31}                 # what a node returned

new_state = {**state, **update}      # merge: {"name": "Ana", "age": 31}
```

`{**a, **b}` means "copy everything from `a`, then overwrite with everything from `b`."
You'll rarely write that line yourself. LangGraph does it for you, but now you know what's
happening.

---

## ✏️ Your task

Open [exercise.py](exercise.py), complete the 3 TODOs, and run:

```powershell
.\.venv\Scripts\python module0_warmup\exercise.py
```
