# ★ Final challenge: chat with your own documents (15 min to start, then homework)

Everything from this course, pointed at **your** files: an agentic RAG assistant with memory
that answers from the notes in `final_challenge/my_docs/`, plus a **citation checker**.

```
                 ┌──────────────┐
                 ▼              │
START ──► [ agent ] ────────► [ tools ]                 search_docs over YOUR notes
              │
              └──► [ check_citations ] ──► END          flags any [id] that doesn't exist
```

## Your documents

`my_docs/` starts with two sample notes files (`plants.md`, `bike.md`). Once the self-check
passes, **replace them with your own** `.md` or `.txt` files: recipes, study notes, a hobby, a
manual. Separate paragraphs with a blank line, so each idea becomes its own chunk.

> **Privacy:** in `live` mode, the chunks your search finds are sent to Anthropic's API to answer
> the question. Only use documents you're comfortable sending. `fake` mode never leaves your computer.

## What's new: checking citations in code

Claude is told to cite sources like `[plants-1]`. An AI can still occasionally cite an id that
doesn't exist. So after the final answer, a plain Python node checks every cited id:

```python
import re
cited = re.findall(r"\[([\w.-]+)\]", answer)      # "Water it [plants-1] ..." -> ['plants-1']
unknown = [i for i in cited if i not in CHUNK_IDS]
```

`re.findall` returns every piece of the text that matches the pattern: here, whatever sits
inside square brackets. If any id is unknown, the node sets a `warning` in the state, and the
chat shows it under the answer.

This is a pattern worth remembering: **let the AI do what it's good at (language), and check it
with ordinary code where you can.**

## Steps

1. Fill in the TODOs in [exercise.py](exercise.py). TODOs 2–5 are your Module 4 code with small changes.
2. Self-check: `.\.venv\Scripts\python final_challenge\exercise.py`
3. Chat for free: `.\.venv\Scripts\python final_challenge\exercise.py fake`
   (try *"how often do I water the fern?"* or *"what tyre pressure for the road bike?"*).
4. Put your own files in `my_docs/` and chat again.

## Stretch goals (bonus 5)

- **a)** Also warn `"No sources cited."` when the agent **searched** during this turn but its
  answer cites nothing (and isn't "I don't know based on the documents.").
- **b)** Show the person which files the answer came from (`source` of each cited chunk).
- **c)** Combine with Course 3: put this assistant behind the web page from Course 3, Module 2.

---

## 🎓 What you've learned

Chunking, word vectors and cosine similarity, top-k search, grounded prompts with citations,
skipping the model when there's nothing to say, agentic retrieval with query rewriting and
memory, and checking an AI's output with code. That's RAG, built from first principles.

**Where to go next:** swap `vectorize()` for a real **embedding model**, and store the vectors in
a **vector database** so you can search thousands of documents. Ask Claude when you're ready.
