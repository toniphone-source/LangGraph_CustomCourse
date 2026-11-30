# Module 4: Managing the context window (20 min)

Claude is **stateless**: every call sends the whole conversation again. A long chat with a few big tool
results grows fast, and that has three costs:

- **money**: you pay for every input token of every call (Module 1),
- **speed**: more input takes longer to read,
- **the limit**: the context window is big (1M tokens on Opus 5.5) but not endless.

```
START ──► [ compact ] ──► [ agent ] ◄──► [ tools ]
              │               └──► END
              └─ history over TOKEN_LIMIT and the last turn finished?
                 → summary = Claude("Summarize the conversation so far ...")
                 → the history becomes ONE message: "Summary of the conversation so far: ..." + new question
```

## Measure first

A rough rule: **1 token ≈ 4 characters** of English text. `estimate_tokens()` uses that on the JSON of the
messages. It's good enough to decide *when* to act. For an exact count, the API has a free endpoint (Bonus 4).

`tool_result_share()` usually shows that most of the context is **tool results**, not the chat. That's why
Module 2 truncates long results: the cheapest token is the one you never add.

## Compaction: summarize, then start fresh

When the history is too long, ask Claude to summarize it, then **replace** the whole history with one
message that holds the summary and the new question:

```python
return {"messages": Overwrite([{"role": "user", "content":
            f"Summary of the conversation so far:\n{summary}\n\n{question['content']}"}]),
        "compactions": 1}
```

`messages` has the `operator.add` reducer, so returning a list would **append** it. `Overwrite(...)` (from
`langgraph.types`) tells LangGraph to replace the value this one time.

Two rules make compaction safe:

1. **Only at a turn boundary.** Never in the middle of a tool round: a `tool_use` must stay next to its
   `tool_result`. `turn_finished()` checks that the last message is a finished assistant answer.
2. **Replace everything, keep nothing.** Newer Claude models keep their reasoning tied to the exact
   history that produced it. Editing old messages or deleting some of them can make the API reject the
   request. A clean summary plus the new question is the shape recommended for client-side compaction.

The summary prompt asks Claude to keep **file names, numbers, decisions and open tasks**, because after
compacting the summary is all it has.

## Or let the API do it

The Claude API can also manage context on its side (beta features): it can **clear old tool results** or
**compact** automatically when a threshold is reached. In production, prefer those over editing the
history yourself. Writing compaction by hand here shows you what they do, and gives you the option when a
platform doesn't offer them.

---

## ✏️ Your task

In [exercise.py](exercise.py): `estimate_tokens`, `tool_result_share`, `turn_finished` and the `compact`
node. `TOKEN_LIMIT` is tiny (500) on purpose.

```powershell
.\.venv\Scripts\python module4_context\exercise.py          # self-check (free)
.\.venv\Scripts\python module4_context\exercise.py fake     # chat, free pretend Claude
```

In fake mode read four files one by one (`read menu.md`, `read todo.md`, `read orders.csv`,
`read notes/ideas.md`), then ask `what did we talk about earlier?`. Watch the context line: the message
count drops to 2 and `compactions` goes to 1.

**Bonus 4 (live mode only):** print the exact token count next to your estimate:
`client.messages.count_tokens(model=MODEL, messages=state["messages"], system=SYSTEM, tools=specs).input_tokens`.
How far off is the 4-characters rule?
