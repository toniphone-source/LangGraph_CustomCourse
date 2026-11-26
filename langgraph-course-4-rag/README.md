# LangGraph Course 4: RAG, answering from your documents (≈ 90 min)

**Who this is for:** you finished Course 2. You can build a LangGraph agent with Claude, tools
and memory.
**What you'll be able to do after this course:** build an assistant that answers questions from
**your own documents**, cites its sources, says "I don't know" when the documents don't cover a
question, and decides by itself when and what to search.

> **RAG = Retrieval-Augmented Generation.** First **retrieve** the few pieces of your documents
> that match the question, then let Claude **generate** an answer using only those pieces.

---

## The big idea

```
 your documents ──► chunks ──► search ──► best 3 chunks ──► Claude ──► answer with [sources]
    Module 1        Module 1   Module 2                    Module 3
                                  └──────── Module 4: Claude decides when and what to search ─┘
```

You'll build the search engine yourself in plain Python (word vectors and cosine similarity), so
you see exactly how retrieval works. Real systems swap in an embedding model; Module 2 explains how.

---

## Schedule

| # | Module | Time | You will build |
|---|---|---|---|
| 1 | [From documents to chunks](module1_chunking/LESSON.md) | 15 min | a chunker for the coffee shop's documents |
| 2 | [Search: finding the right chunks](module2_retrieval/LESSON.md) | 20 min | a small search engine (tokens, vectors, cosine similarity) |
| 3 | [The RAG graph](module3_rag_graph/LESSON.md) | 20 min | retrieve → generate, with citations and "I don't know" |
| 4 | [Agentic RAG](module4_agentic_rag/LESSON.md) | 20 min | an agent with a `search_docs` tool and memory |
| ★ | [Chat with your own documents](final_challenge/LESSON.md) | 15 min, then homework | your notes + a citation checker |

The knowledge base in [docs/](docs/) belongs to a fictional coffee shop.

---

## Setup (first time only)

You need **Python 3.10 or newer** and **VS Code**. Unzip or keep this folder at a **short path**
(e.g. `C:\LangGraph\...`), because very long Windows paths can break the setup.

1. Double-click **`setup.cmd`**. It creates `.venv` and installs LangGraph and the Anthropic SDK.
2. **API key: optional.** Every exercise runs for free. Only `live` mode needs a key, in a `.env`
   file in this folder or its parent: `ANTHROPIC_API_KEY=sk-ant-...`. Never share that file.
3. In VS Code: **File → Open Folder…** → this folder, then open a terminal.

---

## How to run the exercises

| Mode | Command (example) | What it does | Cost |
|---|---|---|---|
| **Self-check** | `.\.venv\Scripts\python module1_chunking\exercise.py` | checks your code (a fake Claude where needed) | free |
| **Try** (Modules 1–2) | `.\.venv\Scripts\python module2_retrieval\exercise.py try` | play with your chunker / search engine | free |
| **Fake** (Modules 3, 4, ★) | `.\.venv\Scripts\python module3_rag_graph\exercise.py fake` | ask questions; a *pretend* Claude quotes the best chunk | free |
| **Live** (Modules 3, 4, ★) | `.\.venv\Scripts\python module3_rag_graph\exercise.py live` | the real Claude | a few cents |

`rag_library.py` holds ready-made versions of Modules 1–3, so later modules work even if an
earlier exercise isn't finished. Treat it like a solution: don't read it until you've done those.

---

## Progress tracker

- [ ] Module 1: chunks look right in `try` mode
- [ ] Module 2: my search finds the right chunks
- [ ] Module 3: the RAG graph answers with citations, and says "I don't know" for tea
- [ ] Module 4: the agent searches when needed
- [ ] Final challenge: chatting with my own notes
