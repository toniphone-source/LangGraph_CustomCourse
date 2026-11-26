# Module 3: The RAG graph (20 min)

Time to put Claude in. Retrieval and generation become **nodes**, and a router skips Claude when
the search finds nothing:

```
                              chunks found ──► [ generate ] ──┐   Claude answers from the chunks
START ──► [ retrieve ] ──┤                                    ├──► END
                              nothing found ─► [ no_answer ] ─┘   "I don't know based on the documents."
```

## The state

```python
class State(TypedDict):
    question: str     # input
    chunks: list      # set by retrieve (your Module 2 search, ready-made in rag_library)
    answer: str       # set by generate or no_answer
```

## The prompt: the heart of RAG

Claude gets **one user message** holding the sources and the question:

```
Sources:
[shipping-2] Standard shipping takes 3 to 5 business days and costs $4.90. Shipping is free on orders over $40.
[shipping-3] Express shipping takes 1 to 2 business days and costs $12.50. ...

Question: How long does standard shipping take?
```

plus a **system prompt** with three rules:

```python
RAG_SYSTEM = ("Answer the question using ONLY the sources provided. After each fact, cite the source id "
              "in square brackets, like [shipping-2]. If the sources don't contain the answer, reply "
              "exactly: I don't know based on the documents.")
```

| Rule | Why |
|---|---|
| **Only the sources** | Claude knows a lot about coffee in general, but *your* shop's prices and rules are what matter. This keeps answers grounded in your documents. |
| **Cite `[id]`** | The person can check where each fact came from, and you can check it in code (Bonus 3). |
| **Say "I don't know"** | A confident wrong answer is worse than no answer. |

Claude's answer looks like:

> Standard shipping takes 3 to 5 business days and costs $4.90 [shipping-2].

## Building the prompt string

Two new string tools:

```python
lines = [f"[{c['id']}] {c['text']}" for c in chunks]    # a list comprehension: one line per chunk
sources = "\n".join(lines)                              # glue the lines with newlines
prompt = f"Sources:\n{sources}\n\nQuestion: {question}"
```

`[... for c in chunks]` is a **list comprehension**: a one-line `for` loop that builds a list.
It's the same as:

```python
lines = []
for c in chunks:
    lines.append(f"[{c['id']}] {c['text']}")
```

## Why skip Claude when nothing is found?

If the search returns nothing, the documents probably don't cover the question. Calling Claude
anyway costs money, and it's exactly the situation where a model is most tempted to fill the gap
from general knowledge. A router (Course 1, Module 2) answers directly instead:

```python
def route_after_retrieve(state) -> Literal["generate", "no_answer"]:
    return "generate" if state["chunks"] else "no_answer"
```

An empty list counts as `False` in an `if`, so `if state["chunks"]` means "if any chunks were found".

---

## ✏️ Your task

Build the RAG graph in [exercise.py](exercise.py):

```powershell
.\.venv\Scripts\python module3_rag_graph\exercise.py          # self-check (free)
.\.venv\Scripts\python module3_rag_graph\exercise.py fake     # ask questions, free pretend Claude
.\.venv\Scripts\python module3_rag_graph\exercise.py live     # real Claude (needs an API key)
```

In fake mode, try *"How much does Volcano Dark cost?"*, *"Can I return an opened bag?"* and
*"Do you sell tea?"*. The pretend Claude answers with the best-matching chunk from your sources.

**Bonus 3:** add a `check_citations` node after `generate`. It finds every `[id]` in the answer
(`re.findall(r"\[([\w-]+)\]", answer)`) and, if one of them is **not** among the retrieved chunks'
ids, adds `" (warning: unknown source)"` to the answer. That's a simple check for invented sources.
