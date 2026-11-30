"""
SOLUTION: Module 7, cutting cost 2: effort, output, model and batch
    Every change here can make answers WORSE, so every change is measured on the eval:

        config --run_eval--> rows --scorecard--> pass rate | cost per COMPLETED task | p95 seconds

    effort  low / medium / high     how much Claude thinks (thinking is billed as output)
    output  "at most two sentences" shorter answers, fewer output tokens
    model   a router: Haiku for simple questions, Sonnet for questions with several parts
    batch   half price for work nobody is waiting for (a nightly job, an eval run)

Self-check (free):                       .venv/Scripts/python module7_tradeoffs/exercise.py
The sweep table (free, pretend Claude):  .venv/Scripts/python module7_tradeoffs/exercise.py fake
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import re
from course_helpers import BATCH_DISCOUNT, HAIKU, OPUS, SHORT_ANSWERS, SONNET, SUPPORT_SYSTEM
from obs_library import run_eval, scorecard   # ready-made: run the eval with a config, and score it

STABLE = {"system": SUPPORT_SYSTEM, "toolset": "lean", "cache": True}            # Module 6's config D
CONFIGS = {
    "opus, effort high": {**STABLE, "model": OPUS, "effort": "high"},
    "opus, effort medium": {**STABLE, "model": OPUS, "effort": "medium"},
    "opus, effort low": {**STABLE, "model": OPUS, "effort": "low"},
    "opus, low, short answers": {**STABLE, "model": OPUS, "effort": "low", "system": SUPPORT_SYSTEM + SHORT_ANSWERS},
    "haiku for everything": {**STABLE, "model": HAIKU, "effort": "low", "system": SUPPORT_SYSTEM + SHORT_ANSWERS},
}
# -----------------------------------------------------------------------------


def is_complex(question):
    return " and " in question.lower() or len([p for p in re.split(r"[.?!]\s+", question.strip()) if p]) > 1


def route_model(question):
    return SONNET if is_complex(question) else HAIKU


CONFIGS["routed, low, short answers"] = {**STABLE, "model": route_model, "effort": "low",
                                         "system": SUPPORT_SYSTEM + SHORT_ANSWERS}


def sweep(configs):
    return {name: scorecard(run_eval(config)) for name, config in configs.items()}


def best(results, min_pass):
    good = {name: r for name, r in results.items() if r["pass_rate"] >= min_pass}
    return min(good, key=lambda name: good[name]["cost_per_completed"]) if good else None


def nightly_cost(rows, batch):
    total = sum(r["cost"] for r in rows)
    return total * BATCH_DISCOUNT if batch else total


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    import obs_library as ref
    from course_helpers import EVAL_CASES
    try:
        got = {c["id"]: bool(is_complex(c["question"])) for c in EVAL_CASES}
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    want = {c["id"]: c["type"] == "complex" for c in EVAL_CASES}
    if got != want:
        wrong = [k for k in want if got[k] != want[k]]
        print(f"[FAIL] TODO 1: is_complex is wrong for {wrong}")
        return
    print("[PASS] TODO 1: is_complex finds the 3 questions with several parts")
    try:
        got = [route_model(c["question"]) for c in EVAL_CASES]
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    if got != [SONNET if c["type"] == "complex" else HAIKU for c in EVAL_CASES]:
        print(f"[FAIL] TODO 2: complex -> SONNET, the rest -> HAIKU; got {got}")
        return
    print("[PASS] TODO 2: route_model")
    routed = CONFIGS.get("routed, low, short answers")
    if not routed or routed.get("model") is not route_model or routed.get("effort") != "low" or routed.get("system") != SUPPORT_SYSTEM + SHORT_ANSWERS:
        print("[FAIL] TODO 3: add CONFIGS['routed, low, short answers'] with model=route_model, effort low, short answers")
        return
    print("[PASS] TODO 3: the routed config")
    try:
        results = sweep(CONFIGS)
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    want = {name: ref.scorecard(ref.run_eval(c)) for name, c in CONFIGS.items()}
    if list(results or {}) != list(want) or any(results[n] != want[n] for n in want):
        print("[FAIL] TODO 4: sweep should give scorecard(run_eval(config)) for each config, in order")
        return
    print(f"[PASS] TODO 4: swept {len(results)} configs")
    try:
        picks = (best(results, 1.0), best(results, 0.5), best(results, 1.01))
    except Exception as e:
        print(f"[FAIL] TODO 5 crashed: {type(e).__name__}: {e}")
        return
    if picks != ("routed, low, short answers", "haiku for everything", None):
        print(f"[FAIL] TODO 5: expected ('routed, low, short answers', 'haiku for everything', None), got {picks}")
        return
    print("[PASS] TODO 5: best -> with a 100% quality bar the router wins; with a 50% bar Haiku alone would (don't!)")
    rows = ref.run_eval(CONFIGS["opus, effort low"])
    try:
        got = (nightly_cost(rows, False), nightly_cost(rows, True))
    except Exception as e:
        print(f"[FAIL] TODO 6 crashed: {type(e).__name__}: {e}")
        return
    total = sum(r["cost"] for r in rows)
    if abs(got[0] - total) > 1e-12 or abs(got[1] - total * BATCH_DISCOUNT) > 1e-12:
        print(f"[FAIL] TODO 6: expected {total} and {total * BATCH_DISCOUNT}, got {got}")
        return
    print(f"[PASS] TODO 6: the same 10 tasks as a nightly batch: ${got[0]:.5f} -> ${got[1]:.5f}")
    print("\nModule 7 complete! The sweep table:  .\\.venv\\Scripts\\python module7_tradeoffs\\exercise.py fake")


def run():
    results = sweep(CONFIGS)
    print(f"  {'config':28} {'pass':>5} {'$/task':>9} {'$/completed':>11} {'out tok':>7} {'p95 s':>6}")
    for name, r in results.items():
        print(f"  {name:28} {r['pass_rate']:5.0%} ${r['cost_per_task']:.5f} ${r['cost_per_completed']:10.5f} "
              f"{r['output_tokens']:7.0f} {r['p95_seconds']:6.2f}")
    print(f"\n  best with every answer right: {best(results, 1.0)}")
    print("  (Haiku alone is the cheapest, even per completed task, but it misses the second part of a two-part")
    print("   question: 3 customers in 10 get an incomplete answer. The quality bar comes first, then the price.)")


if __name__ == "__main__":
    if "fake" in sys.argv[1:] or "live" in sys.argv[1:]:
        run()
    else:
        check()
