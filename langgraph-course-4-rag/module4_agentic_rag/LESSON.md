# Module 4: Agentic RAG, letting Claude search (20 min)

## The limits of a fixed pipeline

Module 3's graph **always** searches, **once**, with the user's **exact words**. That breaks in
three everyday situations:

| The person says | What goes wrong |
|---|---|
| *"Hi!"* | it searches the documents for "hi" anyway |
| *"When will my **delivery** arrive?"* | it searches for "delivery", but the docs say "shipping" (Module 2's weakness) |
| *"What does Volcano Dark cost, and do you ship to Peru?"* | two topics, one search: one of them may not make the top 3 |
| *"And express?"* (a follow-up) | without the previous question, "express" alone is vague |

## The fix: search is just a tool

Give Claude a `search_docs` tool and let the agent loop from Course 2 do the rest:

```
                 ┌──────────────┐
                 ▼              │   tools = run search_docs(query) and return the chunks as text
START ──► [ agent ] ────────► [ tools ]
              │
              └──► END        (Claude has what it needs, or no search was needed)
```

Now Claude can:

- **skip** the search for small talk,
- **rewrite the query** in better words (*delivery* → it searches *"shipping time"*),
- **search several times** for a two-part question,
- **use the conversation** (with a checkpointer) to understand *"and express?"*.

This is called **agentic RAG**: an agent that *decides* how to retrieve, instead of a fixed
pipeline.

## The tool returns text

A tool result's `content` is text, so `search_docs` turns the chunks into lines, the same
`[id] text` format as your Module 3 prompt:

```python
def search_docs(query):
    results = search(query, CHUNKS, k=3)
    if not results:
        return "No matching documents."
    return format_sources(results)        # "[shipping-2] Standard shipping ...\n[shipping-3] ..."
```

The `[id]` in front of each chunk is what lets Claude cite its sources.

## Writing the tool description matters

Claude decides when and how to call a tool **only from its description**, so tell it what's in
the documents and how to search well:

```python
"description": "Search the coffee shop's documents (shipping, returns, products, store, loyalty). "
               "Use short keyword queries, e.g. 'express shipping price'."
```

## Trade-offs

| | Fixed pipeline (Module 3) | Agentic (Module 4) |
|---|---|---|
| Claude calls per question | exactly 1 | 1 to several |
| Cost and speed | cheaper, faster, predictable | more flexible, a bit more expensive |
| Handles follow-ups, rewording, multi-part questions | no | yes |

Neither is "better". Simple FAQ bots often use the pipeline; assistants use the agent.

---

## ✏️ Your task

Build the agentic RAG assistant in [exercise.py](exercise.py): the tool description, the search
function, and the agent loop with memory (all things you've done before, in a new combination).

```powershell
.\.venv\Scripts\python module4_agentic_rag\exercise.py          # self-check (free)
.\.venv\Scripts\python module4_agentic_rag\exercise.py fake     # chat, free pretend Claude
.\.venv\Scripts\python module4_agentic_rag\exercise.py live     # real Claude (needs an API key)
```

In fake mode each search is printed, so you can watch the agent use the tool. (The pretend Claude
always searches with your exact words; the real Claude rewrites queries and decides when to search.)

**Bonus 4:** limit the agent to **3 searches per question**. When `tools` sees that Claude
already searched 3 times since the last user message, return a tool_result saying
`"Search limit reached. Answer with what you have."` instead of searching again. It's the same
"max attempts" idea as Course 1's guessing robot.
