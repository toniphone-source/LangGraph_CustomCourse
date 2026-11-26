"""
SOLUTION: Module 1, from documents to chunks
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files

DOCS = pathlib.Path(__file__).resolve().parents[1] / "docs"   # the folder with the .md files
# -----------------------------------------------------------------------------


def load_documents(folder):
    docs = []
    for path in sorted(pathlib.Path(folder).iterdir()):
        if path.suffix in (".md", ".txt"):
            docs.append({"source": path.name, "text": path.read_text(encoding="utf-8")})
    return docs


def split_paragraphs(text):
    paragraphs = []
    for block in text.split("\n\n"):
        block = block.strip()
        if block and not block.startswith("#"):
            paragraphs.append(" ".join(block.split()))
    return paragraphs


def chunk_document(doc, max_words=50):
    stem = pathlib.Path(doc["source"]).stem
    chunks = []
    for paragraph in split_paragraphs(doc["text"]):
        words = paragraph.split()
        for start in range(0, len(words), max_words):
            piece = " ".join(words[start:start + max_words])
            chunks.append({"id": f"{stem}-{len(chunks) + 1}", "source": doc["source"], "text": piece})
    return chunks


def load_chunks(folder, max_words=50):
    chunks = []
    for doc in load_documents(folder):
        chunks.extend(chunk_document(doc, max_words))
    return chunks


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    ok = True
    try:
        docs = load_documents(DOCS)
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    names = [d.get("source") for d in docs or []]
    if names == ["loyalty.md", "products.md", "returns.md", "shipping.md", "store.md"] \
            and docs[0].get("text", "").startswith("# Loyalty program"):
        print("[PASS] TODO 1: loaded the 5 documents, sorted by name")
    else:
        print(f"[FAIL] TODO 1: expected the 5 .md files sorted by name, got {names}")
        return

    try:
        paragraphs = split_paragraphs("# Title\n\nFirst   line\nstill first.\n\n\n\nSecond.\n")
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    if paragraphs == ["First line still first.", "Second."]:
        print("[PASS] TODO 2: paragraphs split, heading skipped, spaces tidied")
    else:
        print(f"[FAIL] TODO 2: expected ['First line still first.', 'Second.'], got {paragraphs}")
        print("       Hint: skip empty blocks and blocks starting with '#'; tidy with ' '.join(block.split())")
        return

    try:
        shipping = chunk_document(docs[3])
    except Exception as e:
        print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
        return
    ids = [c.get("id") for c in shipping or []]
    sizes = [len(c.get("text", "").split()) for c in shipping or []]
    if ids == ["shipping-1", "shipping-2", "shipping-3", "shipping-4", "shipping-5"] and sizes == [23, 18, 50, 13, 9] \
            and all(c.get("source") == "shipping.md" for c in shipping):
        print("[PASS] TODO 3: shipping.md -> 5 chunks; the 63-word paragraph was cut into 50 + 13 words")
    else:
        print(f"[FAIL] TODO 3: expected ids shipping-1..shipping-5 with word counts [23, 18, 50, 13, 9]")
        print(f"       got ids {ids}, word counts {sizes}")
        ok = False

    try:
        chunks = load_chunks(DOCS)
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    if chunks and len(chunks) == 19 and chunks[0].get("id") == "loyalty-1" and chunks[-1].get("id") == "store-3":
        print("[PASS] TODO 4: 19 chunks from all documents (loyalty-1 ... store-3)")
    else:
        print(f"[FAIL] TODO 4: expected 19 chunks from loyalty-1 to store-3, got {len(chunks or [])}")
        ok = False

    if ok:
        print("\nModule 1 complete! See all your chunks:")
        print("  .\\.venv\\Scripts\\python module1_chunking\\exercise.py try")


def try_it():
    for chunk in load_chunks(DOCS):
        print(f"[{chunk['id']}] ({len(chunk['text'].split())} words) {chunk['text']}\n")


if __name__ == "__main__":
    try_it() if "try" in sys.argv[1:] else check()
