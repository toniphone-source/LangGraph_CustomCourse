# ★ Final challenge: your own chatbot (5 min to start, then homework)

Time to combine everything into a program you can actually **talk to**.

You'll build a **to-do assistant** that runs in your terminal:

```
You: hi
Bot: Hi! I'm your to-do assistant. Type 'help' to see what I can do.
You: todo buy coffee
Bot: Saved: buy coffee
You: todo call mom
Bot: Saved: call mom
You: list
Bot: Your to-dos:
  1. buy coffee
  2. call mom
You: quit
Bot: Bye!
```

## The graph you'll build

```
                         ┌──► [ greet ]    ──┐
                         ├──► [ add_todo ] ──┤
START ──► [ classify ] ──┼──► [ list ]     ──┼──► END
                         └──► [ help ]     ──┘
```

| What you need | Where you learned it |
|---|---|
| State with a `TypedDict` | Module 0 + 1 |
| A `classify` node + router | Module 2 |
| `todos` list that grows (reducer) | Module 4A |
| Remembers between messages (checkpointer + thread_id) | Module 4B |
| The chat loop: `while True: input(...)` | Module 3 + plain Python |

## Rules

| User types | Intent | Bot replies |
|---|---|---|
| `hi` or `hello` | greet | `Hi! I'm your to-do assistant. Type 'help' to see what I can do.` |
| `todo <task>` | add_todo | `Saved: <task>` |
| `list` | list | the numbered list, or `You have no to-dos yet.` |
| anything else | help | `Commands: hi, todo <task>, list, quit` |

`quit` is handled by the `while` loop in plain Python, not by the graph (already written for you).

## How to work on it

1. Open [exercise.py](exercise.py) and fill in the TODOs.
2. Test it automatically:
   ```powershell
   .\.venv\Scripts\python final_challenge\exercise.py test
   ```
3. Then chat with it for real:
   ```powershell
   .\.venv\Scripts\python final_challenge\exercise.py
   ```

## Stretch goals (bonus 5, pick any)

- **a)** Count how many messages the user has sent in this conversation and add a `stats`
  command. (Hint: an `Annotated[int, operator.add]` field. Every message adds 1.)
- **b)** Add a `done <number>` command that removes a to-do. Tricky! `operator.add` can only
  add. You'll need to write **your own reducer function** `def my_reducer(old, new): ...`
  and use `Annotated[list[str], my_reducer]`. Ask Claude for a hint if you get stuck.
- **c)** Ask for the user's name at startup and use it as the `thread_id`, so each person gets
  their own to-do list.

---

## 🎓 What's next: Course 2

Look at your `classify` node. Right now it uses `if "todo" in text`. That's brittle: it won't
understand *"remind me to buy coffee"*.

In **Course 2** you'll replace that `classify` function with a call to a real AI model (an LLM),
and the rest of your graph stays the same. That's the payoff of learning the skeleton first.
You'll also learn **tools** (letting the AI call your Python functions) and the
**prebuilt agent** pattern.

When you're ready, tell Claude: *"Start LangGraph Course 2."*
