"""
Module 1: From documents to chunks (plain Python, no Claude yet)

Self-check:          .venv/Scripts/python module1_chunking/exercise.py
See your chunks:     .venv/Scripts/python module1_chunking/exercise.py try
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files

DOCS = pathlib.Path(__file__).resolve().parents[1] / "docs"   # the folder with the .md files
# -----------------------------------------------------------------------------


# TODO 1: load_documents(folder)
#   Return a list with one dict per .md or .txt file in the folder, SORTED by file name:
#     [{"source": "loyalty.md", "text": "<the whole file>"}, ...]
#   HINT: for path in sorted(pathlib.Path(folder).iterdir()):
#             if path.suffix in (".md", ".txt"): ...
#   HINT: path.name is "loyalty.md", path.read_text(encoding="utf-8") is the content
#   EXAMPLE
#     load_documents(DOCS)
#     -> [{"source": "loyalty.md",  "text": "# Loyalty program\n\nEvery purchase earns 1 point per dollar..."},
#         {"source": "products.md", "text": "..."},
#         {"source": "returns.md",  "text": "..."},
#         {"source": "shipping.md", "text": "..."},
#         {"source": "store.md",    "text": "..."}]
def load_documents(folder):
    carpeta = pathlib.Path(folder)
    List = []
    for path in sorted(carpeta.iterdir()):
        if path.suffix in (".md", ".txt"):        # every file in the folder, sorted by name
            text = path.read_text(encoding="utf-8")
            Value = {"source": path.name, "text": text}
            List.append(Value)
    return List


# TODO 2: split_paragraphs(text)
#   Return the list of paragraphs:
#   - split on blank lines:  text.split("\n\n")
#   - .strip() each block; skip empty blocks and headings (blocks starting with "#")
#   - tidy each paragraph into one line with single spaces:  " ".join(block.split())
#   EXAMPLE
#     split_paragraphs("# Title\n\nFirst   line\nstill first.\n\n\n\nSecond.")
#     -> ["First line still first.", "Second."]
#     (the "# Title" heading is skipped, the empty block is skipped, the extra spaces and \n are tidied)
def split_paragraphs(text):
    paragraphs = []
    for block in text.split("\n\n"):
        block = block.strip()
        if block and not block.startswith("#"):
            paragraphs.append(" ".join(block.split()))
    return paragraphs




# TODO 3: chunk_document(doc, max_words=50)
#   Turn one document dict into a list of chunk dicts:
#     {"id": "<file name without .md>-<n>", "source": doc["source"], "text": "<piece>"}
#   - one chunk per paragraph, but a paragraph with more than max_words words is cut into
#     pieces of max_words words (see LESSON.md)
#   - n counts 1, 2, 3... per DOCUMENT
#   HINT: pathlib.Path(doc["source"]).stem gives "shipping" from "shipping.md"
#   HINT: n can be len(chunks) + 1 at the moment you add a chunk
#   EXAMPLE
#     chunk_document({"source": "notes.md", "text": "# Notes\n\nOne two three four five.\n\nSix seven."},
#                    max_words=3)
#     -> [{"id": "notes-1", "source": "notes.md", "text": "One two three"},
#         {"id": "notes-2", "source": "notes.md", "text": "four five."},
#         {"id": "notes-3", "source": "notes.md", "text": "Six seven."}]
#     (the 5-word paragraph is longer than 3 words, so it is cut into "One two three" + "four five.")


def chunk_document(doc, max_words=50):
    stem = pathlib.Path(doc["source"]).stem
    chunks = []
    for paragraph in split_paragraphs(doc["text"]):
        words = paragraph.split()
        for start in range(0, len(words), max_words):
            piece = " ".join(words[start:start + max_words])
            chunks.append({"id": f"{stem}-{len(chunks) + 1}", "source": doc["source"], "text": piece})
    return chunks


# TODO 4: load_chunks(folder, max_words=50)
#   All chunks of all documents in the folder, in one list (documents in sorted order).
#   HINT: a loop over load_documents(folder), extending a list with chunk_document(doc, max_words)
#   EXAMPLE
#     load_chunks(DOCS)
#     -> [{"id": "loyalty-1", "source": "loyalty.md", "text": "Every purchase earns 1 point per dollar spent. ..."},
#         {"id": "loyalty-2", ...}, {"id": "loyalty-3", ...}, {"id": "products-1", ...},
#         ...
#         {"id": "store-3", ...}]                                  19 chunks in total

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
