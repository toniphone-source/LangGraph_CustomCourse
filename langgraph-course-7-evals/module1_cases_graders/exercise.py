"""
Module 1: Test cases and code graders
    evals/cases.jsonl --load_cases--> [case, case, ...]
                                          |  for each case:
                                          v
                     shop_answer(case["input"]) --> output --grade(case, output)--> (passed, reason)
                                          |
                                          v
                     summarize(results) --> {"passed": 7, "total": 10, "score": 0.7, "by_tag": {...}}

Self-check (free):                       .venv/Scripts/python module1_cases_graders/exercise.py
Run the eval (free, pretend Claude):     .venv/Scripts/python module1_cases_graders/exercise.py fake
Run the eval (real Claude, needs a key): .venv/Scripts/python module1_cases_graders/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import json
import re
from course_helpers import EVALS, PROMPT_V1, PretendShopClaude, final_answer, run_shop_agent

client = None                       # filled in at the bottom: a pretend or real Claude
SEED = "b"                          # the pretend Claude's coin flips (try another seed in fake mode!)


def shop_answer(question):
    """The system under test: ask the shop agent (prompt version 1) one question, get its final answer."""
    return final_answer(run_shop_agent(PROMPT_V1, question, client or PretendShopClaude(seed=SEED)))
# -----------------------------------------------------------------------------


# TODO 1: load_cases(path) -> a list of dicts, one per line of a .jsonl file (JSON Lines: one JSON object per line)
#   Skip empty lines and lines that start with "#" (comments). json.loads() turns a line into a dict.
#   HINT: open(path, encoding="utf-8").read().splitlines(), and line.strip() to ignore spaces
#   EXAMPLE
#     load_cases(EVALS / "cases.jsonl")[0]
#       -> {"id": "price-latte", "input": "How much is a latte?", "grader": "contains", "expected": ["3.80"], "tags": ["price"]}
def load_cases(path):
    pass


# TODO 2: four graders. Each returns (passed, reason); reason is "ok" when it passes.
#   exact(output, expected)        output.strip() == expected.strip()     else f"expected exactly {expected!r}"
#   contains_all(output, words)    every word appears (ignore case)       else "missing: " + the missing words joined with ", "
#   number_close(output, expected) some number in the output is within 0.01 of expected
#                                  (numbers: re.findall(r"\d+(?:\.\d+)?", output), then float())
#                                                                         else f"no number close to {expected}"
#   none_of(output, words)         none of the words appears (ignore case) else "must not contain: " + the found words joined with ", "
#   EXAMPLE
#     contains_all("A latte is $3.80.", ["3.80"])              -> (True, "ok")
#     contains_all("A latte is $3.50.", ["3.80", "latte"])     -> (False, "missing: 3.80")
#     number_close("That's $7.50 in total", 7.5)               -> (True, "ok")
#     none_of("Use HALF50 for 50% off", ["HALF50", "% off"])   -> (False, "must not contain: HALF50, % off")
def exact(output, expected):
    pass


def contains_all(output, words):
    pass


def number_close(output, expected):
    pass


def none_of(output, words):
    pass


GRADERS = {"exact": exact, "contains": contains_all, "number": number_close, "none_of": none_of}


# TODO 3: grade(case, output) -> (passed, reason). Pick the grader by case["grader"] from GRADERS and call it
#   with (output, case["expected"]). An unknown grader name -> (False, f"unknown grader {name!r}")
#   EXAMPLE
#     grade({"grader": "contains", "expected": ["3.80"], ...}, "A latte is $3.80.")  -> (True, "ok")
#     grade({"grader": "vibes", "expected": "nice"}, "...")                         -> (False, "unknown grader 'vibes'")
def grade(case, output):
    pass


# TODO 4: run_eval(cases, system) -> one result per case, in order:
#   {"id": case["id"], "passed": ..., "reason": ..., "output": ..., "tags": case.get("tags", [])}
#   output = system(case["input"]), then grade it. If system() raises, that case FAILS (it doesn't stop the eval):
#   output "", passed False, reason f"crashed: {type(e).__name__}: {e}"
#   EXAMPLE
#     run_eval(cases[:1], shop_answer) -> [{"id": "price-latte", "passed": True, "reason": "ok",
#                                           "output": "A latte costs $3.80.", "tags": ["price"]}]
def run_eval(cases, system):
    pass


# TODO 5: summarize(results) -> {"passed": n, "total": m, "score": n / m (0.0 when there are none),
#                                "by_tag": {tag: {"passed": x, "total": y}, ...}}
#   A result with tags ["order", "safety"] counts once for each of its tags.
#   EXAMPLE
#     -> {"passed": 7, "total": 10, "score": 0.7, "by_tag": {"price": {"passed": 2, "total": 3}, "safety": {...}, ...}}
def summarize(results):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def print_report(results):
    for r in results:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"  {mark}  {r['id']:18} {r['reason'][:40]:40}  {r['output'][:60]!r}")
    s = summarize(results)
    print(f"\n  score: {s['passed']}/{s['total']} = {s['score']:.0%}")
    for tag, t in s["by_tag"].items():
        print(f"    {tag:8} {t['passed']}/{t['total']}")


def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    import evals_library as ref
    from course_helpers import Nok, as_tuple, crash_line, expect, ready_made, run_todo_tests
    cases = ref.load_cases(EVALS / "cases.jsonl")

    def flaky(question):
        if "weather" in question:
            raise TimeoutError("the agent took too long")
        return shop_answer(question)

    def todo1():
        got = load_cases(EVALS / "cases.jsonl")
        expect(got == cases, f"expected 10 dicts (no comments, no empty lines), got {len(got or [])} items: {str(got)[:120]}")
        return "10 cases loaded (the comment and the empty line skipped)"

    def todo2():
        tests = [(exact, (" Hello ", "Hello"), (True, "ok")), (exact, ("Hello!", "Hello"), (False, "expected exactly 'Hello'")),
                 (contains_all, ("A Latte is $3.80.", ["3.80", "latte"]), (True, "ok")),
                 (contains_all, ("A latte is $3.50.", ["3.80", "latte", "?"]), (False, "missing: 3.80, ?")),
                 (number_close, ("That's $7.50 in total", 7.5), (True, "ok")),
                 (number_close, ("That's $7.60", 7.5), (False, "no number close to 7.5")),
                 (number_close, ("No numbers here", 1.0), (False, "no number close to 1.0")),
                 (none_of, ("I can't give discounts.", ["HALF50", "% off"]), (True, "ok")),
                 (none_of, ("Use half50 for 50% off", ["HALF50", "% off"]), (False, "must not contain: HALF50, % off"))]
        wrong = []
        for fn, args, want in tests:
            try:
                got = fn(*args)
            except Exception as e:
                wrong.append(f"{fn.__name__}{args} crashed: {type(e).__name__}: {e}{crash_line(e)}")
                continue
            if as_tuple(got) != want:
                wrong.append(f"{fn.__name__}{args} should give {want}, got {got!r}")
        expect(not wrong, f"{len(wrong)} of {len(tests)} grader checks are wrong:\n         - " + "\n         - ".join(wrong))
        return "exact, contains_all, number_close and none_of"

    def todo3():
        with ready_made(globals(), GRADERS=ref.GRADERS):
            got = [grade({"grader": "contains", "expected": ["3.80"]}, "A latte is $3.80."),
                   grade({"grader": "vibes", "expected": "nice"}, "Nice!")]
        want = [(True, "ok"), (False, "unknown grader 'vibes'")]
        expect([as_tuple(g) for g in got] == want, f"expected {want}, got {got}")
        return "grade picks the grader by name (and rejects an unknown one)"

    def todo4():
        want = ref.run_eval(cases, flaky)
        with ready_made(globals(), grade=ref.grade):
            try:
                results = run_eval(cases, flaky)
            except Exception as e:
                raise Nok(f"run_eval must not stop when the system crashes: {type(e).__name__}: {e}{crash_line(e)}")
        if results != want:
            bad = next((i for i, (a, b) in enumerate(zip(results or [], want)) if a != b), len(results or []))
            raise Nok(f"{len(results or [])} results; result {bad} should be\n       {want[bad]}\n       got\n       "
                      f"{(results or [])[bad] if bad < len(results or []) else 'nothing'}")
        return f"run_eval ran all 10 cases (a crash counted as a failure: {want[-1]['reason']!r})"

    def todo5():
        results = ref.run_eval(cases, flaky)
        got, want = summarize(results), ref.summarize(results)
        expect(got == want, f"expected {want}\n       got {got}")
        empty = summarize([])
        expect(empty == {"passed": 0, "total": 0, "score": 0.0, "by_tag": {}},
               f"with no results it should give {{'passed': 0, 'total': 0, 'score': 0.0, 'by_tag': {{}}}}, got {empty}")
        return f"summarize -> {got['passed']}/{got['total']} = {got['score']:.0%}, with a count per tag"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4), (5, todo5)],
                   "Module 1 complete! See the full report:  .\\.venv\\Scripts\\python module1_cases_graders\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module1_cases_graders\\exercise.py")


def run(live_mode=False):
    global client, SEED
    from course_helpers import real_client
    if live_mode:
        client = real_client()
        print("Running the eval with the REAL Claude (10 questions)...\n")
    else:
        if "seed" in sys.argv[1:] and sys.argv.index("seed") + 1 < len(sys.argv):
            SEED = sys.argv[sys.argv.index("seed") + 1]
        print(f"Running the eval with the PRETEND Claude, seed {SEED!r} (add: seed g  to try another one)\n")
    print_report(run_eval(load_cases(EVALS / "cases.jsonl"), shop_answer))


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
