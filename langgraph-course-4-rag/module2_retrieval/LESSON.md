# Module 2: Search, finding the right chunks (20 min)

The **R** in RAG. Given a question, score every chunk and keep the best few. You'll build a real
(small) search engine in about 25 lines of plain Python.

## Step 1: tokens: text → a list of useful words

```python
tokenize("How long does SHIPPING take?")     # ['long', 'shipping', 'take']
```

Three tricks:

1. **Lowercase and keep only letters/digits:** `re.findall(r"[a-z0-9]+", text.lower())`.
   `re` is Python's pattern-matching module; `[a-z0-9]+` means "one or more letters or digits", so
   punctuation disappears.
2. **Drop stopwords:** words like *the, is, how, does* appear everywhere, so they don't help tell
   chunks apart. The exercise gives you the `STOPWORDS` set.
3. **A tiny stemmer:** cut a final `s` from words longer than 3 letters, so *coffees* matches
   *coffee* and *returns* matches *return*. (*express* becomes *expres*, but it becomes *expres*
   everywhere, so matching still works.)

## Step 2: a vector: words → counts

A **vector** here is just "how many times each word appears". Python's `Counter` builds it:

```python
from collections import Counter
Counter(["coffee", "bag", "coffee"])     # Counter({'coffee': 2, 'bag': 1})
```

A `Counter` behaves like a dict, and a missing word counts as `0` (no `KeyError`).

## Step 3: cosine similarity: how alike are two vectors?

**Cosine similarity** gives a score from **0.0** (no words in common) to **1.0** (same words in
the same proportions). The recipe:

```
            sum of (count in A × count in B) for each word in both
cosine = ───────────────────────────────────────────────────────────
              length of A  ×  length of B

length of a vector = square root of (sum of each count squared)
```

Worked example: question `{shipping: 1, take: 1}` vs chunk `{shipping: 1, day: 2}`:

```
top    = shipping 1×1                    = 1      (only "shipping" is in both)
length = √(1² + 1²) = 1.414   and   √(1² + 2²) = 2.236
cosine = 1 / (1.414 × 2.236)             = 0.316
```

Dividing by the lengths keeps a long chunk from winning just by repeating words more often.
`math.sqrt()` is the square root.

## Step 4: search: score everything, keep the top k

```python
scored = []
for chunk in chunks:
    score = cosine(q, vectorize(chunk["text"]))
    if score > 0:
        scored.append({**chunk, "score": round(score, 3)})    # a COPY of the chunk, plus its score

scored.sort(key=lambda c: c["score"], reverse=True)          # best first
return scored[:k]                                            # the first k
```

- `{**chunk, "score": ...}` makes a **new** dict with everything from `chunk` plus a `score`, so the
  original chunk isn't changed.
- `.sort(key=lambda c: c["score"], reverse=True)` sorts by each item's score, biggest first.
  `lambda c: c["score"]` is a tiny function: "given an item, use its score".

## ⚠️ What word-matching search can't do

Try these in `try` mode:

| Question | Best chunk found | Why it fails |
|---|---|---|
| *When will my **delivery** arrive?* | a **returns** chunk | the docs say *shipping*, not *delivery*: different words, same meaning |
| *When is the store **open** on Saturday?* | the store **address** | the hours chunk says *opening*, not *open* |

**Embeddings** fix this. An **embedding model** turns text into a vector that captures *meaning*,
so *delivery* and *shipping* land close together. Real RAG systems use one (for example Voyage AI,
the provider Anthropic recommends, or a small open-source model running on your computer). The
good news: **everything else stays the same.** You'd only swap `vectorize()` for a call to the
embedding model, and cosine similarity and top-k search work exactly as you're writing them now.

---

## ✏️ Your task

Build `tokenize`, `vectorize`, `cosine` and `search` in [exercise.py](exercise.py). The chunks
come ready-made from `rag_library.py`, so this module doesn't depend on Module 1.

```powershell
.\.venv\Scripts\python module2_retrieval\exercise.py          # self-check
.\.venv\Scripts\python module2_retrieval\exercise.py try      # type questions, see what your search finds
```

**Bonus 2:** add a few **synonyms** to `tokenize` (for example, turn *delivery* into *shipping*
and *opening* into *open*) and check in `try` mode that the two failing questions now find the
right chunk. That's a hand-made version of what embeddings do automatically.
