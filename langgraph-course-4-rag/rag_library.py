"""
Ready-made RAG building blocks for LangGraph Course 4.

These are working versions of what YOU build in Modules 1-3 (chunking, search, prompt). Later
modules import them from here, so a mistake in an earlier exercise can't break a later one.
Treat this file like a solution: finish Modules 1-3 before reading it.
"""
import math
import pathlib
import re
from collections import Counter

COURSE = pathlib.Path(__file__).resolve().parent
DOCS = COURSE / "docs"

# ---------------------------------------------------------------------------
# Module 1: documents -> chunks
# ---------------------------------------------------------------------------
def load_documents(folder=DOCS):
    """Every .md / .txt file in the folder, sorted by name: [{"source": "shipping.md", "text": "..."}]"""
    files = sorted(p for p in pathlib.Path(folder).iterdir() if p.suffix in (".md", ".txt"))
    return [{"source": p.name, "text": p.read_text(encoding="utf-8")} for p in files]


def split_paragraphs(text):
    """Paragraphs = blocks separated by a blank line. Headings (lines starting with #) are skipped."""
    paragraphs = []
    for block in text.split("\n\n"):
        block = block.strip()
        if block and not block.startswith("#"):
            paragraphs.append(" ".join(block.split()))      # tidy: one line, single spaces
    return paragraphs


def chunk_document(doc, max_words=50):
    """One chunk per paragraph; a paragraph longer than max_words is cut into pieces of max_words words."""
    stem = pathlib.Path(doc["source"]).stem
    chunks = []
    for paragraph in split_paragraphs(doc["text"]):
        words = paragraph.split()
        for start in range(0, len(words), max_words):
            piece = " ".join(words[start:start + max_words])
            chunks.append({"id": f"{stem}-{len(chunks) + 1}", "source": doc["source"], "text": piece})
    return chunks


def load_chunks(folder=DOCS, max_words=50):
    """All chunks of all documents in the folder."""
    return [chunk for doc in load_documents(folder) for chunk in chunk_document(doc, max_words)]


# ---------------------------------------------------------------------------
# Module 2: search
# ---------------------------------------------------------------------------
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "to", "of", "and", "or", "in", "on",
    "at", "for", "with", "by", "from", "it", "its", "this", "that", "do", "does", "did", "can", "i",
    "you", "we", "our", "your", "my", "me", "what", "how", "when", "where", "which", "who", "why",
    "much", "many", "there", "their", "them", "they", "if", "so", "not", "as", "have", "has", "had",
    "will", "would", "should", "could", "about", "any", "all", "after", "before", "get", "us",
}


def tokenize(text):
    """'How long does SHIPPING take?' -> ['long', 'shipping', 'take']"""
    words = re.findall(r"[a-z0-9]+", text.lower())
    tokens = []
    for w in words:
        if w in STOPWORDS:
            continue
        if len(w) > 3 and w.endswith("s"):      # a tiny "stemmer": coffees -> coffee, returns -> return
            w = w[:-1]
        tokens.append(w)
    return tokens


def vectorize(text):
    """Text -> word counts: Counter({'coffee': 2, 'bag': 1})"""
    return Counter(tokenize(text))


def cosine(a, b):
    """How similar two word-count vectors are: 0.0 (nothing in common) to 1.0 (same words, same mix)."""
    dot = sum(a[w] * b[w] for w in a if w in b)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def search(question, chunks, k=3):
    """The k chunks most similar to the question (score > 0 only), best first. Each gets a "score"."""
    q = vectorize(question)
    scored = []
    for chunk in chunks:
        score = cosine(q, vectorize(chunk["text"]))
        if score > 0:
            scored.append({**chunk, "score": round(score, 3)})
    scored.sort(key=lambda c: c["score"], reverse=True)
    return scored[:k]


# ---------------------------------------------------------------------------
# Module 3: the prompt
# ---------------------------------------------------------------------------
RAG_SYSTEM = ("Answer the question using ONLY the sources provided. After each fact, cite the source id "
              "in square brackets, like [shipping-2]. If the sources don't contain the answer, reply "
              "exactly: I don't know based on the documents.")

NO_ANSWER = "I don't know based on the documents."


def format_sources(chunks):
    """[shipping-2] Standard shipping takes ...   (one line per chunk)"""
    return "\n".join(f"[{c['id']}] {c['text']}" for c in chunks)


def build_prompt(question, chunks):
    """The user message Claude receives: the sources, a blank line, then the question."""
    return f"Sources:\n{format_sources(chunks)}\n\nQuestion: {question}"
