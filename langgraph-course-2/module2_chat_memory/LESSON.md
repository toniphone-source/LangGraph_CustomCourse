# Module 2: A chatbot with memory (15 min)

## Claude has no memory of its own

Every call to Claude is independent. If you say *"My name is Ana"* in one call and ask
*"What's my name?"* in the next, Claude has no idea, **unless you send the whole conversation
again every time**:

```python
messages = [
    {"role": "user",      "content": "My name is Ana."},
    {"role": "assistant", "content": "Nice to meet you, Ana!"},
    {"role": "user",      "content": "What's my name?"},
]
# Claude reads all three and answers: "Your name is Ana."
```

So "chat memory" just means: **keep a growing list of messages and send all of it each time.**

## You already know how to do that

That's Course 1, Module 4: a **reducer** to grow a list, and a **checkpointer** to keep it
between runs:

```python
class State(TypedDict):
    messages: Annotated[list, operator.add]     # every node's new messages get ADDED

graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "ana"}} # one thread = one conversation
```

Each turn of the chat:

1. You `invoke` the graph with **only the new user message**.
2. The reducer adds it to the saved conversation.
3. The `chatbot` node sends **all** messages to Claude.
4. The node returns Claude's reply as **one new assistant message**, and the reducer adds it too.

```
turn 1:  [user]                                 → chatbot → [user, assistant]
turn 2:  [user, assistant, user]                → chatbot → [user, assistant, user, assistant]
```

## Saving Claude's reply: keep *everything*

Claude's reply can contain several blocks, including hidden "thinking" blocks. When you send
the conversation back, **Claude needs its earlier replies exactly as it wrote them**. So save all
the blocks, converted to plain dicts:

```python
response = call_claude(client, state["messages"])
assistant_message = {
    "role": "assistant",
    "content": [block.to_dict() for block in response.content],   # every block, as a dict
}
return {"messages": [assistant_message]}       # a list with ONE new message (reducer adds it)
```

`block.to_dict()` turns a block object into a normal dict, e.g.
`{"type": "text", "text": "Nice to meet you, Ana!"}`. Plain dicts are easy to save and to read.

Reading the text back out of a saved message is a loop over its blocks:

```python
last = result["messages"][-1]      # [-1] = the last item of a list
text = "".join(b["text"] for b in last["content"] if b["type"] == "text")
```

## Full example

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from course_helpers import call_claude, real_client

client = real_client()

class State(TypedDict):
    messages: Annotated[list, operator.add]

def chatbot(state: State) -> dict:
    response = call_claude(client, state["messages"], system="You are a friendly pirate.")
    return {"messages": [{"role": "assistant",
                          "content": [b.to_dict() for b in response.content]}]}

builder = StateGraph(State)
builder.add_node("chatbot", chatbot)
builder.add_edge(START, "chatbot")
builder.add_edge("chatbot", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
graph.invoke({"messages": [{"role": "user", "content": "Hi, I'm Ana"}]}, config)
result = graph.invoke({"messages": [{"role": "user", "content": "What's my name?"}]}, config)
print(len(result["messages"]))   # 4: user, assistant, user, assistant
```

---

## ✏️ Your task

Build a **chatbot with memory** in [exercise.py](exercise.py), plus a small `ask()` function that
sends one message and returns Claude's answer as text.

```powershell
.\.venv\Scripts\python module2_chat_memory\exercise.py
.\.venv\Scripts\python module2_chat_memory\exercise.py live
```

In live mode, tell Claude your name, chat a bit, then ask what your name is.

**Bonus 2:** change `SYSTEM_PROMPT` to give your chatbot a personality (a chef, a coach, a
pirate...) and chat with it live.
