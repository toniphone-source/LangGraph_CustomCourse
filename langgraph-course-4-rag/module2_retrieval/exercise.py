"""
Module 2: Search, finding the right chunks (plain Python, no Claude yet)

Self-check:                   .venv/Scripts/python module2_retrieval/exercise.py
Try your search engine:       .venv/Scripts/python module2_retrieval/exercise.py try
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import math
import re
from collections import Counter
from rag_library import load_chunks   # ready-made chunks (same as your Module 1)
# -----------------------------------------------------------------------------

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "to", "of", "and", "or", "in", "on",
    "at", "for", "with", "by", "from", "it", "its", "this", "that", "do", "does", "did", "can", "i",
    "you", "we", "our", "your", "my", "me", "what", "how", "when", "where", "which", "who", "why",
    "much", "many", "there", "their", "them", "they", "if", "so", "not", "as", "have", "has", "had",
    "will", "would", "should", "could", "about", "any", "all", "after", "before", "get", "us",
}


# TODO 1: tokenize(text) -> list of words
#   1. words = re.findall(r"[a-z0-9]+", text.lower())
#   2. skip words that are in STOPWORDS
#   3. tiny stemmer: if a word is longer than 3 letters and ends with "s", cut the last letter
#      (HINT: word[:-1] is the word without its last letter)
#   "How long does SHIPPING take? Coffees!"  ->  ['long', 'shipping', 'take', 'coffee']
#   EXAMPLE
#     tokenize("Do you ship coffees to Canada?")
#     -> ["ship", "coffee", "canada"]
#     ("do", "you", "to" are stopwords; "coffees" -> "coffee"; "ship" stays: it doesn't end with "s")
def tokenize(text):
    tokens = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOPWORDS:
            continue
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]
        tokens.append(word)
    return tokens



# TODO 2: vectorize(text) -> Counter of word counts
#   HINT: one line, using Counter and your tokenize()
#   EXAMPLE
#     vectorize("coffee bag coffee")
#     -> Counter({"coffee": 2, "bag": 1})
def vectorize(text):
    return Counter(tokenize(text)) 


# TODO 3: cosine(a, b) -> number between 0.0 and 1.0
#   1. dot = sum of a[w] * b[w] for every word w that is in BOTH
#   2. length of a = math.sqrt(sum of every count squared); same for b
#   3. if either length is 0, return 0.0   (an empty vector: nothing to compare)
#   4. return dot / (length_a * length_b)
#   HINT: sum(a[w] * b[w] for w in a if w in b)
#   HINT: a.values() gives all the counts of a
#   EXAMPLE
#     cosine(Counter({"coffee": 2, "bag": 1}), Counter({"coffee": 1, "tea": 1}))
#     -> 0.632...       dot = 2*1 = 2,  length_a = sqrt(4+1) = 2.236,  length_b = sqrt(1+1) = 1.414
#                       2 / (2.236 * 1.414) = 0.632
#     cosine(Counter({"coffee": 1}), Counter({"tea": 1}))   -> 0.0   (no word in common)
#     cosine(Counter(), Counter({"tea": 1}))                -> 0.0   (empty vector)
def cosine(a, b):
    dot = sum(a[w] * b[w] for w in a if w in b)
    length_a = math.sqrt(sum(v * v for v in a.values()))
    length_b = math.sqrt(sum(v * v for v in b.values()))
    if length_a == 0 or length_b == 0:
        return 0.0
    return dot / (length_a * length_b)

    


# TODO 4: search(question, chunks, k=3) -> the k best chunks, best first
#   - score every chunk:  cosine(vectorize(question), vectorize(chunk["text"]))
#   - keep only chunks with score > 0, as a COPY with the score added:
#       {**chunk, "score": round(score, 3)}
#   - sort by score, biggest first, and return the first k
#   HINT: the code in LESSON.md, Step 4
#   EXAMPLE
#     search("How long does standard shipping take?", load_chunks(), k=3)
#     -> [{"id": "shipping-2", "source": "shipping.md",
#          "text": "Standard shipping takes 3 to 5 business days and costs $4.90. ...", "score": 0.485},
#         {"id": "shipping-3", "source": "shipping.md",
#          "text": "Express shipping takes 1 to 2 business days and costs $12.50. ...", "score": 0.298}]
#     (only 2 results although k=3: every other chunk scored 0)
#     search("Do you sell tea?", load_chunks())   -> []
def search(question, chunks, k=3):
    scored = []
    for chunk in chunks:
        score= cosine(vectorize(question), vectorize(chunk["text"]))
        if score > 0:
            scored.append({**chunk, "score": round(score, 3)})
    scored.sort(key=lambda c: c["score"], reverse=True)          # best first
    return scored[:k] 


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    ok = True
    try:
        tokens = tokenize("How long does SHIPPING take? Coffees!")
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if tokens == ["long", "shipping", "take", "coffee"]:
        print("[PASS] TODO 1: tokenize -> ['long', 'shipping', 'take', 'coffee']")
    else:
        print(f"[FAIL] TODO 1: expected ['long', 'shipping', 'take', 'coffee'], got {tokens}")
        print("       Hint: lowercase + re.findall, skip STOPWORDS, cut a final 's' from words longer than 3")
        return

    try:
        vector = vectorize("Coffee, coffee and a bag")
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    if vector == Counter({"coffee": 2, "bag": 1}):
        print("[PASS] TODO 2: vectorize -> Counter({'coffee': 2, 'bag': 1})")
    else:
        print(f"[FAIL] TODO 2: expected Counter({{'coffee': 2, 'bag': 1}}), got {vector!r}")
        return

    cases = [
        (Counter({"coffee": 1}), Counter({"coffee": 1}), 1.0, "identical"),
        (Counter({"coffee": 1}), Counter({"tea": 1}), 0.0, "nothing in common"),
        (Counter({"shipping": 1, "take": 1}), Counter({"shipping": 1, "day": 2}), 0.316, "the worked example"),
        (Counter(), Counter({"tea": 1}), 0.0, "an empty vector"),
    ]
    for a, b, want, label in cases:
        try:
            got = cosine(a, b)
        except Exception as e:
            print(f"[FAIL] TODO 3 crashed on {label}: {type(e).__name__}: {e}")
            if label == "an empty vector":
                print("       Hint: if either length is 0, return 0.0 BEFORE dividing")
            return
        if got is None or round(got, 3) != want:
            print(f"[FAIL] TODO 3: cosine for {label} should be {want}, got {got}")
            return
    print("[PASS] TODO 3: cosine works (identical = 1.0, nothing in common = 0.0, worked example = 0.316)")

    chunks = load_chunks()
    try:
        found = search("How long does standard shipping take?", chunks)
        none = search("Do you sell tea?", chunks)
        two = search("Can I return an opened bag of coffee?", chunks, k=2)
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    got = [(c.get("id"), c.get("score")) for c in found or []]
    if got == [("shipping-2", 0.485), ("shipping-3", 0.298)]:
        print("[PASS] TODO 4: 'How long does standard shipping take?' -> shipping-2 (0.485), shipping-3 (0.298)")
    else:
        print(f"[FAIL] TODO 4: expected [('shipping-2', 0.485), ('shipping-3', 0.298)], got {got}")
        print("       Hint: keep only score > 0, round(score, 3), sort biggest first")
        ok = False
    if none == []:
        print("[PASS] TODO 4: 'Do you sell tea?' finds nothing (no chunk mentions tea)")
    else:
        print(f"[FAIL] TODO 4: 'Do you sell tea?' should find [], got {[c.get('id') for c in none or []]}")
        ok = False
    if [c.get("id") for c in two or []] == ["returns-1", "returns-2"]:
        print("[PASS] TODO 4: k=2 returns only the 2 best")
    else:
        print(f"[FAIL] TODO 4: with k=2 expected ['returns-1', 'returns-2'], got {[c.get('id') for c in two or []]}")
        ok = False
    if "score" in chunks[0]:
        print("[FAIL] TODO 4: search changed the original chunks. Add the score to a COPY: {**chunk, 'score': ...}")
        ok = False

    if ok:
        print("\nModule 2 complete! Try your search engine:")
        print("  .\\.venv\\Scripts\\python module2_retrieval\\exercise.py try")


def try_it():
    chunks = load_chunks()
    print("Ask a question about the coffee shop (shipping, returns, products, store, loyalty).")
    print("Type 'quit' to exit.\n")
    while True:
        question = input("Question: ")
        if question.strip().lower() == "quit":
            break
        print(f"   tokens: {tokenize(question)}")
        results = search(question, chunks)
        if not results:
            print("   (no chunk shares a word with that question)\n")
        for c in results:
            print(f"   {c['score']:.3f}  [{c['id']}] {c['text'][:90]}...")
        print()


if __name__ == "__main__":
    try_it() if "try" in sys.argv[1:] else check()
