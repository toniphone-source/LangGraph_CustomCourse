# Module 1: From documents to chunks (15 min)

## What RAG is, in one picture

**RAG = Retrieval-Augmented Generation.** Claude doesn't know *your* documents (your shop's
return policy, your notes, your company handbook). Instead of hoping, you:

```
                   ┌──────────── 1. RETRIEVE ─────────────┐   ┌────── 2. GENERATE ──────┐
 question ──►  search your documents for the best pieces  ──►  Claude answers using ONLY
                                                                those pieces, with sources
```

The whole course builds this step by step:

| Module | Step |
|---|---|
| **1 (this one)** | Cut documents into small pieces ("chunks") |
| 2 | Search: find the chunks that match a question |
| 3 | The RAG graph: retrieve → generate, with citations |
| 4 | Agentic RAG: Claude decides when and what to search |
| ★ | Chat with your own documents |

## Why chunks?

You could send Claude *all* your documents with every question. With a handful of short files
that even works, but it gets slow and expensive fast, and a long pile of text makes it harder
for the model to focus on the part that matters. So instead you:

1. cut every document into **chunks** (a paragraph or so each),
2. give each chunk an **id** (like `shipping-2`) so answers can **cite** it,
3. later, send Claude only the 3 most relevant chunks.

```
docs/shipping.md ──► shipping-1: "Orders placed before 2 pm ship the same business day..."
                     shipping-2: "Standard shipping takes 3 to 5 business days..."
                     shipping-3: "Express shipping takes 1 to 2 business days..."
```

## How we cut: paragraphs, with a size limit

A paragraph is usually about **one idea**, so it's a good chunk. In text files, paragraphs are
separated by a **blank line**, which is `"\n\n"` (two newlines) in Python:

```python
text = "First paragraph.\n\nSecond paragraph."
text.split("\n\n")          # ['First paragraph.', 'Second paragraph.']
```

Two details:

- **Skip headings.** Lines starting with `#` (like `# Shipping`) are titles, not content.
- **Limit the size.** A very long paragraph would make a huge chunk, so cut it into pieces of at
  most `max_words` words:

```python
words = paragraph.split()                         # list of words
for start in range(0, len(words), 50):            # 0, 50, 100, ... (steps of 50)
    piece = " ".join(words[start:start + 50])     # words 0-49, then 50-99, ...
```

`range(0, 120, 50)` gives `0, 50, 100`, and `words[100:150]` safely returns whatever is left,
even if that's fewer than 50 words.

## Each chunk is a dict

```python
{"id": "shipping-2", "source": "shipping.md", "text": "Standard shipping takes 3 to 5 ..."}
```

- `id` = file name without `.md`, a dash, and a counter starting at **1** for each document,
- `source` = the file it came from,
- `text` = the chunk itself.

## Reading files with `pathlib`

```python
import pathlib

folder = pathlib.Path("docs")
for path in sorted(folder.iterdir()):         # every file in the folder, sorted by name
    print(path.name)                          # "loyalty.md"
    print(path.stem)                          # "loyalty"  (name without the extension)
    print(path.suffix)                        # ".md"
    text = path.read_text(encoding="utf-8")   # the whole file as one string
```

---

## ✏️ Your task

Write the chunker in [exercise.py](exercise.py), then look at your chunks:

```powershell
.\.venv\Scripts\python module1_chunking\exercise.py          # self-check
.\.venv\Scripts\python module1_chunking\exercise.py try      # print every chunk
```

Open the files in [docs/](../docs/) too: they're the knowledge base of a (fictional) coffee
shop you'll use for the whole course.

**Bonus 1:** add **overlap**: each piece of a long paragraph also repeats the last 10 words of
the previous piece. Real RAG systems do this so an idea cut in half still appears whole in at
least one chunk. *(The self-check expects no overlap, so try it on a copy.)*
