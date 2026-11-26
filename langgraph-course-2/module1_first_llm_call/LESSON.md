# Module 1: Claude inside a node (15 min)

## A node can ask an AI

In Course 1 every node was plain Python. Now one of them will send a question to Claude and
put the answer in the state. To LangGraph it's still just a node: **state in → small dict out.**

```
START ──► [ translate ] ──► END
              │  ▲
              ▼  │  (inside the node: ask Claude, wait for the reply)
            Claude
```

## How you talk to Claude

You send a **list of messages**. Each message is a dict with a `role` and `content`:

```python
messages = [
    {"role": "user", "content": "Translate 'good morning' to Spanish."},
]
```

- `"user"` = something a person says.
- `"assistant"` = something Claude said (you'll use this in Module 2).

You can also give Claude a **system prompt**: instructions on *how* to behave, separate from the
question itself:

```python
system = "You are a translator. Reply with the translation only."
```

## The helper you'll use: `call_claude`

All exercises share the file [course_helpers.py](../course_helpers.py). Its main function:

```python
response = call_claude(client, messages, system="...")   # system is optional
```

Inside, it calls the official Anthropic SDK like this:

```python
client.beta.messages.create(
    model="claude-opus-5-5",          # which Claude model
    max_tokens=16000,                 # upper limit on the reply length
    messages=messages,                # the conversation
    system=system,                    # the instructions
    output_config={"effort": "low"},  # think quickly; fine for simple tasks
    betas=["server-side-fallback-2026-07-01"],
    fallbacks="default",              # safety net: retry on a backup model if Claude declines
)
```

You don't need to memorize this. That's why it lives in a helper.

## Reading the reply

Claude's reply is a **response object**. Its `content` is a list of **blocks**, because a reply
can contain several kinds of things (text, a tool request, hidden "thinking", ...):

```python
response.content
# [ThinkingBlock(...), TextBlock(type='text', text='Buenos días')]
```

To get just the words, use the second helper:

```python
text_of(response)     # 'Buenos días'
```

## Full example

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from course_helpers import call_claude, real_client, text_of

client = real_client()

class State(TypedDict):
    phrase: str
    spanish: str

def translate(state: State) -> dict:
    response = call_claude(
        client,
        [{"role": "user", "content": state["phrase"]}],
        system="Translate the user's text to Spanish. Reply with the translation only.",
    )
    return {"spanish": text_of(response)}

builder = StateGraph(State)
builder.add_node("translate", translate)
builder.add_edge(START, "translate")
builder.add_edge("translate", END)
graph = builder.compile()

print(graph.invoke({"phrase": "Good morning, friend!"}))
# {'phrase': 'Good morning, friend!', 'spanish': '¡Buenos días, amigo!'}
```

Notice that nothing about the *graph* changed from Course 1. Only what happens *inside* the node.

## The `client` variable in the exercises

In each exercise, `client` starts as `None` at the top of the file. When you run the file, the
bottom of the file fills it in:

- **self-check** → a `FakeClaude` that returns scripted answers (free, always the same),
- **`live`** → the real Claude.

Your node code is identical either way. It just uses whatever `client` is.

---

## ✏️ Your task

Build an **"explain like I'm 5"** graph in [exercise.py](exercise.py):

```
START ──► [ explain ] ──► [ count_words ] ──► END
             (Claude)        (plain Python)
```

Run the self-check, then try it live:

```powershell
.\.venv\Scripts\python module1_first_llm_call\exercise.py
.\.venv\Scripts\python module1_first_llm_call\exercise.py live
```

**Bonus 1:** add a third node, `make_title`, that asks Claude for a 3-word title for the
explanation and stores it in a new `title` field.
