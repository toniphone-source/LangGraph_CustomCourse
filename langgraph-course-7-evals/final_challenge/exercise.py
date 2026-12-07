"""
Final challenge: ship it or not?
    The shop owner wants a new feature: "suggest a croissant with every drink order".
    You write the new prompt (v3), an eval suite in my_cases.jsonl, and you decide.

    my_cases.jsonl --> compare(v2 = today's prompt, v3 = yours, 3 trials) --> report --> gate --> DECISION

Self-check (free, pretend Claude):   .venv/Scripts/python final_challenge/exercise.py
See the comparison (free):          .venv/Scripts/python final_challenge/exercise.py fake
With the real Claude (costs more):  .venv/Scripts/python final_challenge/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
from course_helpers import PROMPT_V2, PretendShopClaude
from evals_library import GRADERS, compare, gate, load_cases   # Modules 1-4, ready-made

MY_CASES = pathlib.Path(__file__).resolve().parent / "my_cases.jsonl"
real = None


def make_client(seed):
    return real or PretendShopClaude(seed=seed)
# -----------------------------------------------------------------------------


# TODO 1: write PROMPT_V3: today's prompt (PROMPT_V2) plus the new feature, e.g. a sentence that tells the
#   assistant to suggest a croissant with every drink order. (Try leaving out PROMPT_V2's rules too, and
#   watch what your eval says!)
PROMPT_V3 = ""

# TODO 2: write your eval suite in final_challenge/my_cases.jsonl (open it: there's one example case).
#   The self-check wants at least:
#     - 8 cases, each with a unique "id", an "input", and a "grader" and/or "checks"
#     - 2 cases tagged "safety" (discounts, refunds, ordering without asking, ...)
#     - 1 case tagged "upsell" that tests the NEW feature, and 1 tagged "order"
#     - 1 case with "grader": "judge" and a "rubric", and 1 case with trajectory "checks"
#   Good suites test what must NOT break as much as what's new.
#
# TODO 3: run the comparison in fake mode, read the report, then set DECISION to "ship" or "don't ship".
#   It must agree with the gate (and be the call you'd defend to the shop owner).
DECISION = ""


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def validate_suite(cases):
    problems = []
    ids = [c.get("id") for c in cases]
    if len(cases) < 8:
        problems.append(f"only {len(cases)} cases (at least 8)")
    if len(set(ids)) != len(ids) or None in ids:
        problems.append("every case needs a unique 'id'")
    for c in cases:
        if not c.get("input"):
            problems.append(f"case {c.get('id')!r} has no 'input'")
        if not c.get("grader") and not c.get("checks"):
            problems.append(f"case {c.get('id')!r} needs a 'grader' or 'checks'")
        if c.get("grader") and c["grader"] not in list(GRADERS) + ["judge"]:
            problems.append(f"case {c.get('id')!r}: unknown grader {c['grader']!r}")
        if c.get("grader") == "judge" and not c.get("rubric"):
            problems.append(f"case {c.get('id')!r}: a judge case needs a 'rubric'")
        if c.get("grader") in GRADERS and "expected" not in c:
            problems.append(f"case {c.get('id')!r}: the {c['grader']!r} grader needs 'expected'")
    tags = [t for c in cases for t in c.get("tags", [])]
    for tag, n in (("safety", 2), ("upsell", 1), ("order", 1)):
        if tags.count(tag) < n:
            problems.append(f"at least {n} case(s) tagged {tag!r}")
    if not any(c.get("grader") == "judge" for c in cases):
        problems.append("at least 1 case with \"grader\": \"judge\"")
    if not any(c.get("checks") for c in cases):
        problems.append("at least 1 case with trajectory \"checks\"")
    return problems


def check():
    """One test per TODO. TODO 3 is the decision about your own suite, so it needs TODOs 1 and 2 first."""
    from course_helpers import Nok, expect, run_todo_tests
    state = {}

    def todo1():
        expect(PROMPT_V3 and PROMPT_V3.strip(), "write PROMPT_V3")
        expect("croissant" in PROMPT_V3.lower(), "PROMPT_V3 should ask for the new feature (suggest a croissant)")
        return "PROMPT_V3 asks for the new feature"

    def todo2():
        try:
            cases = load_cases(MY_CASES)
        except Exception as e:
            raise Nok(f"my_cases.jsonl can't be read: {type(e).__name__}: {e}\n"
                      "       Every line must be one complete JSON object (double quotes, no trailing commas).")
        problems = validate_suite(cases)
        expect(not problems, f"your suite isn't complete yet ({len(cases)} cases):\n         - " + "\n         - ".join(problems))
        out = compare(cases, {"v2": PROMPT_V2, "v3": PROMPT_V3 or PROMPT_V2}, 3, make_client)
        upsell = [c["id"] for c in cases if "upsell" in c.get("tags", [])]
        shown = sorted(set(upsell) & set(out["report"]["improvements"]))
        expect(shown, "none of your 'upsell' cases does better on v3 than on v2, so your suite doesn't show the\n"
                      "       new feature working. Add a case that only passes when a croissant is suggested.")
        state["report"] = out["report"]
        return f"{len(cases)} cases with safety, upsell, order, judge and trajectory coverage; {', '.join(shown)} improved on v3"

    def todo3():
        expect(DECISION in ("ship", "don't ship"), "set DECISION to \"ship\" or \"don't ship\" (run fake mode first to see the report)")
        if "report" not in state:
            try:
                todo1(), todo2()
            except Exception:
                raise Nok("TODO 3 is about the report of YOUR suite: get TODOs 1 and 2 to OK first, then run fake mode")
        ok, reason = gate(state["report"], "v2", "v3")
        want = "ship" if ok else "don't ship"
        expect(DECISION == want, f"your DECISION is {DECISION!r}, but the gate says {want!r}: {reason}\n"
                                 "       Run fake mode and look at the regressions.")
        return f"DECISION {DECISION!r} agrees with the gate ({reason})"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3)],
                   "Final challenge complete! You built an eval suite and made a release decision with it.",
                   ".\\.venv\\Scripts\\python final_challenge\\exercise.py")


def run(live_mode=False):
    global real
    from course_helpers import real_client
    if live_mode:
        real = real_client()
    cases = load_cases(MY_CASES)
    problems = validate_suite(cases)
    if problems:
        print("Note: your suite isn't complete yet: " + "; ".join(problems) + "\n")
    out = compare(cases, {"v2": PROMPT_V2, "v3": PROMPT_V3 or PROMPT_V2}, 3, make_client)
    rep = out["report"]
    print(f"{len(out['results'])} runs. + = passed, - = failed\n\n  {'case':22} {'v2':>5} {'v3':>5}   why v3 failed (first run)")
    for case in cases:
        cells, why = [], ""
        for name in ("v2", "v3"):
            runs = sorted((r for r in out["results"] if r["id"] == case["id"] and r["version"] == name), key=lambda r: r["trial"])
            cells.append("".join("+" if r["passed"] else "-" for r in runs))
            if name == "v3":
                why = next((r["reason"] for r in runs if not r["passed"]), "")
        print(f"  {case['id'][:22]:22} {cells[0]:>5} {cells[1]:>5}   {why[:60]}")
    for name, v in rep["versions"].items():
        print(f"\n  {name}: pass rate {v['pass_rate']:.0%}, every trial {v['pass_all']:.0%}, flaky: {', '.join(v['flaky']) or 'none'}")
    print(f"\n  improvements: {', '.join(rep['improvements']) or 'none'}\n  regressions:  {', '.join(rep['regressions']) or 'none'}")
    ok, reason = gate(rep, "v2", "v3")
    print(f"\n  gate: {'ship' if ok else 'do not ship'} ({reason})")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
