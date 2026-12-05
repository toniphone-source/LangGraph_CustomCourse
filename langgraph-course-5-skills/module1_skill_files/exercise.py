"""
Module 1: What a skill is, and reading skills from disk (plain Python, no Claude yet)

Self-check:          .venv/Scripts/python module1_skill_files/exercise.py
See the catalog:     .venv/Scripts/python module1_skill_files/exercise.py try
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files

SKILLS = pathlib.Path(__file__).resolve().parents[1] / "skills"   # the folder with the skill folders
# -----------------------------------------------------------------------------


# TODO 1: split_frontmatter(text) -> (meta, body)
#   1. if text doesn't start with "---\n": raise ValueError("SKILL.md must start with a '---' line")
#   2. end = text.find("\n---", 4); if end == -1: raise ValueError("... no closing '---' line")
#   3. meta = {} ; for each line of text[4:end].splitlines():
#        key, sep, value = line.partition(":")  -> if sep: meta[key.strip()] = value.strip()
#   4. body = text[end + 4:].strip()
#   5. return meta, body
#   EXAMPLE
#     split_frontmatter("---\nname: demo\ndescription: Says hi. Use when greeting.\n---\n# Demo\n\nSay hi.")
#     -> ({"name": "demo", "description": "Says hi. Use when greeting."}, "# Demo\n\nSay hi.")
#     split_frontmatter("# No frontmatter here")   -> raises ValueError
def split_frontmatter(text):
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a '---' line")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("SKILL.md frontmatter has no closing '---' line")
    meta = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    return meta, text[end + 4:].strip()


# TODO 2: load_skill(folder) -> dict
#   Read folder / "SKILL.md", split it, and return:
#     {"name": meta["name"], "description": meta["description"], "instructions": body,
#      "folder": folder, "files": <sorted names of the OTHER files in the folder>}
#   HINT: folder = pathlib.Path(folder);  folder.iterdir() lists everything in it
#   HINT: "other files" = p.is_file() and p.name != "SKILL.md"   (also skip names ending in ".pyc")
#   EXAMPLE
#     load_skill(SKILLS / "returns-helper")
#     -> {"name": "returns-helper",
#         "description": "Explain the return and refund policy and guide a customer through returning a product. ...",
#         "instructions": "# Returns helper\n\n1. Read policy.md (with the read_skill_file tool) before answering. ...",
#         "folder": WindowsPath(".../skills/returns-helper"),
#         "files": ["policy.md"]}
def load_skill(folder):
    folder = pathlib.Path(folder)
    meta, body = split_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"))
    files = sorted(p.name for p in folder.iterdir()
                   if p.is_file() and p.name != "SKILL.md" and p.suffix != ".pyc")
    return {"name": meta["name"], "description": meta["description"], "instructions": body,
            "folder": folder, "files": files}


# TODO 3: load_catalog(skills_dir) -> {name: skill}
#   For every subfolder of skills_dir (sorted) that contains a SKILL.md, load it.
#   Return a dict from skill name to skill, e.g. {"brand-voice": {...}, ...}
#   HINT: (folder / "SKILL.md").exists()
#   EXAMPLE
#     load_catalog(SKILLS)
#     -> {"brand-voice":         {"name": "brand-voice", ..., "files": []},
#         "returns-helper":      {"name": "returns-helper", ..., "files": ["policy.md"]},
#         "shipping-calculator": {"name": "shipping-calculator", ..., "files": ["rates.md", "tools.py"]}}
def load_catalog(skills_dir):
    catalog = {}
    for folder in sorted(pathlib.Path(skills_dir).iterdir()):
        if (folder / "SKILL.md").exists():
            skill = load_skill(folder)
            catalog[skill["name"]] = skill
    return catalog



# TODO 4: catalog_text(catalog) -> str
#   One line per skill, in the catalog's order:  "- <name>: <description>"
#   joined with "\n". This short text is all the agent sees about skills at first.
#   EXAMPLE
#     catalog_text(load_catalog(SKILLS))
#     -> "- brand-voice: Write replies in Cerro Verde Coffee's friendly brand voice. Use when ...\n"
#        "- returns-helper: Explain the return and refund policy and guide a customer ... Use when ...\n"
#        "- shipping-calculator: Calculate the shipping cost and delivery time of an order. Use when ..."
#     (3 lines, no "\n" at the very end)
def catalog_text(catalog):
    return "\n".join(f"- {s['name']}: {s['description']}" for s in catalog.values())


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    import skills_library as ref
    sample = "---\nname: demo\ndescription: Does things: well. Use when asked.\n---\n# Demo\n\nStep one.\n"
    try:
        got = split_frontmatter(sample)
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    want = ({"name": "demo", "description": "Does things: well. Use when asked."}, "# Demo\n\nStep one.")
    if got != want:
        print(f"[FAIL] TODO 1: expected {want!r}\n       got {got!r}")
        print("       Hint: partition(':') splits at the FIRST colon, so 'Does things: well.' stays whole")
        return
    try:
        split_frontmatter("# No frontmatter here")
        print("[FAIL] TODO 1: text without a '---' first line should raise ValueError")
        return
    except ValueError:
        pass
    except Exception as e:
        print(f"[FAIL] TODO 1: should raise ValueError, raised {type(e).__name__}")
        return
    print("[PASS] TODO 1: frontmatter and body split correctly (and bad files raise ValueError)")

    try:
        skill = load_skill(SKILLS / "returns-helper")
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    want = ref.load_skill(SKILLS / "returns-helper")
    if not isinstance(skill, dict) or any(skill.get(k) != want[k] for k in ("name", "description", "instructions", "files")):
        print(f"[FAIL] TODO 2: load_skill('returns-helper') is wrong")
        for k in ("name", "description", "instructions", "files"):
            if not isinstance(skill, dict) or skill.get(k) != want[k]:
                print(f"       {k}: expected {want[k]!r:.80}, got {(skill or {}).get(k)!r:.80}")
        return
    print("[PASS] TODO 2: load_skill reads name, description, instructions and extra files (['policy.md'])")

    try:
        catalog = load_catalog(SKILLS)
    except Exception as e:
        print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
        return
    if not isinstance(catalog, dict) or list(catalog) != ["brand-voice", "returns-helper", "shipping-calculator"]:
        print(f"[FAIL] TODO 3: expected keys ['brand-voice', 'returns-helper', 'shipping-calculator'], "
              f"got {list(catalog or {})}")
        return
    if catalog["shipping-calculator"].get("files") != ["rates.md", "tools.py"]:
        print(f"[FAIL] TODO 3: shipping-calculator should have files ['rates.md', 'tools.py'], "
              f"got {catalog['shipping-calculator'].get('files')}")
        return
    print("[PASS] TODO 3: the catalog has all 3 skills, sorted by name")

    try:
        text = catalog_text(catalog)
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    want_text = ref.catalog_text(ref.load_catalog(SKILLS))
    if text != want_text:
        print(f"[FAIL] TODO 4: expected:\n{want_text}\n       got:\n{text}")
        return
    print("[PASS] TODO 4: catalog_text gives one '- name: description' line per skill")
    print("\nModule 1 complete! See your catalog and how much text it saves:")
    print("  .\\.venv\\Scripts\\python module1_skill_files\\exercise.py try")


def try_it():
    catalog = load_catalog(SKILLS)
    short = catalog_text(catalog)
    full = "\n\n".join(s["instructions"] for s in catalog.values())
    print("What the agent ALWAYS sees (level 1, the catalog):\n")
    print(short)
    print(f"\n  {len(short)} characters")
    print(f"\nAll instructions together (level 2) would be {len(full)} characters.")
    print("With 3 skills that's a small saving; with 50 skills, loading only the one you need matters a lot.\n")
    for name, skill in catalog.items():
        print(f"[{name}] files: {skill['files'] or 'none'}")


if __name__ == "__main__":
    try_it() if "try" in sys.argv[1:] else check()
