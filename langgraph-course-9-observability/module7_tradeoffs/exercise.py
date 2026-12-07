"""
Module 7: Cutting cost 2, effort, output, model and batch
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


# TODO 1: is_complex(question) -> True when a question has several parts:
#   it contains " and " (ignore case), OR it has more than one sentence:
#   len([p for p in re.split(r"[.?!]\s+", question.strip()) if p]) > 1
#   EXAMPLE
#     is_complex("How much is the french press, and how much is shipping?")  -> True
#     is_complex("Order 1044 arrived broken. How do refunds work?")          -> True
#     is_complex("Do you sell decaf beans?")                                 -> False
def is_complex(question):
    pass


# TODO 2: route_model(question) -> SONNET for complex questions, HAIKU for the rest.
#   The agent calls it with the customer's question before every Claude call (config "model" can be a function).
def route_model(question):
    pass


# TODO 3: CONFIGS["routed, low, short answers"] = like "opus, low, short answers" but with "model": route_model


# TODO 4: sweep(configs) -> {name: scorecard(run_eval(config))} for every config, in order.
#   A scorecard: {"pass_rate", "cost_per_task", "cost_per_completed", "p95_seconds", "output_tokens", "hit_rate"}
def sweep(configs):
    pass


# TODO 5: best(results, min_pass) -> the name with the LOWEST "cost_per_completed" among the results whose
#   "pass_rate" is at least min_pass. None when no config is good enough.
#   This is the rule: never buy a saving with worse answers.
def best(results, min_pass):
    pass


# TODO 6: nightly_cost(rows, batch) -> what a job of these rows costs: the sum of "cost", times BATCH_DISCOUNT when
#   batch is True. (Batch requests run within 24 hours, at half price: fine for a nightly report, wrong for a
#   customer who is waiting.)
def nightly_cost(rows, batch):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    import obs_library as ref
    from course_helpers import EVAL_CASES, expect, ready_made, run_todo_tests, solution
    sol = solution("module7_tradeoffs")
    reference = {}

    def ref_results():
        """scorecard(run_eval(config)) for the reference configs (with the routed one), computed once."""
        if not reference:
            reference.update({name: ref.scorecard(ref.run_eval(c)) for name, c in sol.CONFIGS.items()})
        return reference

    def todo1():
        got = {c["id"]: bool(is_complex(c["question"])) for c in EVAL_CASES}
        want = {c["id"]: c["type"] == "complex" for c in EVAL_CASES}
        wrong = [k for k in want if got[k] != want[k]]
        expect(not wrong, f"is_complex is wrong for {wrong}")
        return "is_complex finds the 3 questions with several parts"

    def todo2():
        with ready_made(globals(), is_complex=sol.is_complex):
            got = [route_model(c["question"]) for c in EVAL_CASES]
        expect(got == [SONNET if c["type"] == "complex" else HAIKU for c in EVAL_CASES], f"complex -> SONNET, the rest -> HAIKU; got {got}")
        return "route_model"

    def todo3():
        routed = CONFIGS.get("routed, low, short answers")
        expect(routed and routed.get("model") is route_model and routed.get("effort") == "low"
               and routed.get("system") == SUPPORT_SYSTEM + SHORT_ANSWERS,
               "add CONFIGS['routed, low, short answers'] with model=route_model, effort low, short answers")
        return "the routed config"

    def todo4():
        results, want = sweep(sol.CONFIGS), ref_results()
        expect(isinstance(results, dict) and list(results) == list(want) and all(results[n] == want[n] for n in want),
               "sweep should give {name: scorecard(run_eval(config))} for each config, in order")
        return f"swept {len(results)} configs"

    def todo5():
        results = ref_results()
        picks = (best(results, 1.0), best(results, 0.5), best(results, 1.01))
        expect(picks == ("routed, low, short answers", "haiku for everything", None),
               f"expected ('routed, low, short answers', 'haiku for everything', None), got {picks}")
        return "best -> with a 100% quality bar the router wins; with a 50% bar Haiku alone would (don't!)"

    def todo6():
        rows = ref.run_eval(CONFIGS["opus, effort low"])
        got = (nightly_cost(rows, False), nightly_cost(rows, True))
        total = sum(r["cost"] for r in rows)
        expect(all(isinstance(g, (int, float)) for g in got) and abs(got[0] - total) < 1e-12
               and abs(got[1] - total * BATCH_DISCOUNT) < 1e-12, f"expected {total} and {total * BATCH_DISCOUNT}, got {got}")
        return f"the same 10 tasks as a nightly batch: ${got[0]:.5f} -> ${got[1]:.5f}"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4), (5, todo5), (6, todo6)],
                   "Module 7 complete! The sweep table:  .\\.venv\\Scripts\\python module7_tradeoffs\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module7_tradeoffs\\exercise.py")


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
