"""
Final challenge: five times cheaper, not one answer worse
    BASELINE  (how the support agent shipped)
       |  step 1: one lever  -> measure on the eval: pass rate, cost per completed task, p95, cache hit rate
       |  step 2: one lever  -> measure ...
       |  ...                   a step that loses quality is reverted, not kept
       v
    your final config:  cost per completed task <= 1/5 of the baseline, every answer still right,
                        the cache working (hit rate >= 50%), and no slower at p95

Self-check (free):                     .venv/Scripts/python final_challenge/exercise.py
Your optimization log (free):          .venv/Scripts/python final_challenge/exercise.py fake
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import re
from course_helpers import HAIKU, OPUS, SHORT_ANSWERS, SONNET, SUPPORT_SYSTEM, clock
from obs_library import run_eval, scorecard   # the eval runner and scorecard, ready-made


def timestamped_system():
    return SUPPORT_SYSTEM + f"\nCurrent time: {clock().now():.3f}"


BASELINE = {"model": OPUS, "effort": "high", "system": timestamped_system, "toolset": "fat", "cache": False,
            "parallel_tools": False}
# The settings you can change: model (a model name or a function question -> model), effort ("low", "medium",
# "high"), system (text or a function), toolset ("fat" or "lean"), cache (True/False), parallel_tools (True/False)
# -----------------------------------------------------------------------------


# TODO 1: my_router(question) -> the model for this question. Simple questions -> HAIKU; questions with several
#   parts (" and ", or more than one sentence) -> SONNET. (Module 7's is_complex + route_model, in one function.)
def my_router(question):
    pass


# TODO 2: STEPS: your optimization, one lever at a time. A list of (what you changed, the full config after it).
#   Each config starts from the previous one ({**previous, "key": new value}) and changes AT MOST 2 settings.
#   At least 4 steps. The self-check measures every step on the eval and rejects a step that loses quality.
#   Ideas, in the order the cost guide recommends: fix the cache (stable prompt + cache on), lean tools,
#   tools side by side, short answers, lower effort, and the model router last.
#   EXAMPLE (the first step)
#     s1 = {**BASELINE, "system": SUPPORT_SYSTEM, "cache": True}
#     STEPS = [("stable prompt + cache", s1), ...]
STEPS = []


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def measure_all():
    rows = [("baseline", BASELINE, scorecard(run_eval(BASELINE)))]
    for name, config in STEPS:
        rows.append((name, config, scorecard(run_eval(config))))
    return rows


def changed(a, b):
    return [k for k in set(a) | set(b) if a.get(k) is not b.get(k) and a.get(k) != b.get(k)]


def check():
    from course_helpers import EVAL_CASES
    try:
        routes = [my_router(c["question"]) for c in EVAL_CASES]
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if routes != [SONNET if c["type"] == "complex" else HAIKU for c in EVAL_CASES]:
        print(f"[FAIL] TODO 1: complex questions -> SONNET, the rest -> HAIKU; got {routes}")
        return
    print("[PASS] TODO 1: my_router")
    if not isinstance(STEPS, list) or len(STEPS) < 4:
        print(f"[FAIL] TODO 2: STEPS needs at least 4 (description, config) steps, got {len(STEPS) if isinstance(STEPS, list) else STEPS}")
        return
    previous = BASELINE
    for name, config in STEPS:
        diff = changed(previous, config)
        if not diff or len(diff) > 2:
            print(f"[FAIL] TODO 2: step {name!r} changes {len(diff)} settings ({', '.join(sorted(diff)) or 'none'}); change 1 or 2 per step")
            return
        previous = config
    print(f"[PASS] TODO 2: {len(STEPS)} steps, each changing 1-2 settings")
    rows = measure_all()
    base = rows[0][2]
    for name, _, s in rows[1:]:
        if s["pass_rate"] < base["pass_rate"]:
            print(f"[FAIL] step {name!r} lost quality: pass rate {s['pass_rate']:.0%} (baseline {base['pass_rate']:.0%}). Revert it.")
            return
    final = rows[-1][2]
    problems = []
    if final["cost_per_completed"] > base["cost_per_completed"] / 5:
        problems.append(f"cost per completed task ${final['cost_per_completed']:.5f} is more than 1/5 of the baseline "
                        f"(${base['cost_per_completed'] / 5:.5f})")
    if final["hit_rate"] < 0.5:
        problems.append(f"cache hit rate {final['hit_rate']:.0%} is under 50%")
    if final["p95_seconds"] > base["p95_seconds"]:
        problems.append(f"p95 {final['p95_seconds']:.2f}s is slower than the baseline's {base['p95_seconds']:.2f}s")
    if problems:
        print("[FAIL] your final config isn't there yet: " + "; ".join(problems))
        return
    print(f"[PASS] every step kept all answers right ({final['pass_rate']:.0%})")
    print(f"[PASS] final: ${base['cost_per_completed']:.5f} -> ${final['cost_per_completed']:.5f} per completed task "
          f"({base['cost_per_completed'] / final['cost_per_completed']:.0f}x cheaper), p95 {base['p95_seconds']:.1f}s -> "
          f"{final['p95_seconds']:.1f}s, cache hit rate {final['hit_rate']:.0%}")
    print("\nFinal challenge complete! See your optimization log:  .\\.venv\\Scripts\\python final_challenge\\exercise.py fake")


def run():
    rows = measure_all()
    base = rows[0][2]["cost_per_completed"]
    print(f"  {'step':28} {'pass':>5} {'$/completed':>11} {'vs baseline':>11} {'p95 s':>6} {'cache':>6} {'out tok':>7}")
    previous = None
    for name, config, s in rows:
        note = "" if previous is None else "  changed: " + ", ".join(sorted(changed(previous, config)))
        print(f"  {name:28} {s['pass_rate']:5.0%} ${s['cost_per_completed']:10.5f} {base / s['cost_per_completed']:10.1f}x "
              f"{s['p95_seconds']:6.2f} {s['hit_rate']:6.0%} {s['output_tokens']:7.0f}{note}")
        previous = config


if __name__ == "__main__":
    if "fake" in sys.argv[1:] or "live" in sys.argv[1:]:
        run()
    else:
        check()
