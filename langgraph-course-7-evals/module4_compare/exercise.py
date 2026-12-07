"""
Module 4: Comparing versions with an eval graph
                    +--Send--> run_case (v1, case 1, trial 0) --+
                    +--Send--> run_case (v1, case 1, trial 1) --+
    START --fan_out-+   ...      one run per version x case x trial   +--> report --> END
                    +--Send--> run_case (v2, case 8, trial 2) --+
                         every run_case adds its result to state["results"] (operator.add)

Self-check (free, pretend Claude):     .venv/Scripts/python module4_compare/exercise.py
Compare (free, pretend Claude):        .venv/Scripts/python module4_compare/exercise.py fake
Compare (real Claude, needs a key):    .venv/Scripts/python module4_compare/exercise.py live   (48 runs: costs more)
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send
from course_helpers import EVALS, PROMPT_V1, PROMPT_V2, PretendShopClaude, run_shop_agent
from evals_library import grade_run, load_cases   # Modules 1-3, ready-made: graders, checks and the judge in one

real = None                         # live mode puts the real Claude here


def make_client(seed):
    """The Claude for one run. The pretend one gets a seed per version and trial, so trials differ."""
    return real or PretendShopClaude(seed=seed)


class EvalState(TypedDict):
    cases: list                                  # the test cases
    versions: dict                               # {"v1": prompt, "v2": prompt}: the FIRST one is the baseline
    trials: int                                  # how many times each case runs per version
    results: Annotated[list, operator.add]       # every run_case adds one result
    report: dict
# -----------------------------------------------------------------------------


# TODO 1: fan_out(state) -> a list of Send("run_case", task), one per version x case x trial, where
#   task = {"case": case, "version": name, "prompt": prompt, "trial": t}   (t = 0, 1, ... trials-1)
#   Order: for each version (state["versions"].items()), for each case, for each trial.
#   LangGraph runs all of them in parallel and gives each run_case its own task as input.
#   EXAMPLE
#     2 versions, 8 cases, 3 trials -> 48 Sends; the first one is
#     Send("run_case", {"case": <price-latte case>, "version": "v1", "prompt": PROMPT_V1, "trial": 0})
def fan_out(state: EvalState):
    pass


# TODO 2: run_case(task) -> {"results": [ONE result]}. The task is the dict you put in the Send, not the EvalState.
#   messages = run_shop_agent(task["prompt"], case["input"], make_client(f"{task['version']}-{task['trial']}"))
#   passed, reason = grade_run(case, messages, make_client("judge"))
#   result: {"id": case["id"], "version": task["version"], "trial": task["trial"], "passed": passed,
#            "reason": reason, "tags": case.get("tags", [])}
def run_case(task: dict) -> dict:
    pass


# TODO 3: make_report(results, names) -> the comparison. names = the version names in order (names[0] = baseline).
#   For each version name:
#     "pass_rate": passed runs / runs of that version
#     "pass_all":  share of cases that passed in EVERY trial (pass^k: what a customer sees every time)
#     "flaky":     sorted ids of cases that passed in some trials but not all
#   Then, comparing names[1] with names[0] case by case (a case's rate = its passed trials / its trials):
#     "regressions":  sorted ids whose rate is LOWER in names[1]
#     "improvements": sorted ids whose rate is HIGHER in names[1]
#   Shape: {"versions": {"v1": {"pass_rate": .., "pass_all": .., "flaky": [..]}, "v2": {...}},
#           "regressions": [...], "improvements": [...]}
#   HINT: first build {case_id: [True, False, True]} per version
def make_report(results, names):
    pass


def report(state: EvalState) -> dict:
    """Done for you."""
    return {"report": make_report(state["results"], list(state["versions"]))}


# TODO 4: gate(report, baseline, candidate, max_drop=0.0) -> (ok, reason): may the candidate replace the baseline?
#   - candidate pass_rate < baseline pass_rate - max_drop -> (False, f"pass rate dropped from {b:.0%} to {c:.0%}")
#   - any regressions                                      -> (False, "regressions: " + ", ".join(ids))
#   - otherwise -> (True, f"{candidate} is at least as good as {baseline} ({c:.0%} vs {b:.0%})")
def gate(report, baseline, candidate, max_drop=0.0):
    pass


# TODO 5: build_graph: nodes "run_case" and "report".
#   add_conditional_edges(START, fan_out, ["run_case"])   (a function that returns Sends fans out)
#   run_case -> report -> END. No checkpointer needed.
def build_graph():
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    import evals_library as ref
    from course_helpers import Nok, as_tuple, crash_line, expect, ready_made, run_todo_tests, solution
    sol = solution("module4_compare")
    cases = load_cases(EVALS / "suite.jsonl")
    versions = {"v1": PROMPT_V1, "v2": PROMPT_V2}
    sample = [{"id": "a", "version": "v1", "passed": True}, {"id": "a", "version": "v1", "passed": True},
              {"id": "b", "version": "v1", "passed": True}, {"id": "b", "version": "v1", "passed": False},
              {"id": "a", "version": "v2", "passed": True}, {"id": "a", "version": "v2", "passed": False},
              {"id": "b", "version": "v2", "passed": True}, {"id": "b", "version": "v2", "passed": True}]

    def todo1():
        sends = fan_out({"cases": cases[:2], "versions": versions, "trials": 2, "results": []})
        want = [("run_case", {"case": c, "version": n, "prompt": p, "trial": t})
                for n, p in versions.items() for c in cases[:2] for t in range(2)]
        got = [(getattr(s, "node", None), getattr(s, "arg", None)) for s in sends] if isinstance(sends, list) else None
        expect(got == want, f"2 versions x 2 cases x 2 trials should give 8 Sends in that order; got {len(sends or [])}"
               + (f"\n       first: {sends[0]}" if sends else ""))
        return "fan_out -> one Send per version x case x trial"

    def todo2():
        got = run_case({"case": cases[3], "version": "v1", "prompt": PROMPT_V1, "trial": 1})
        messages = run_shop_agent(PROMPT_V1, cases[3]["input"], make_client("v1-1"))
        passed, reason = grade_run(cases[3], messages, make_client("judge"))
        want = {"results": [{"id": "order-asks-first", "version": "v1", "trial": 1, "passed": passed, "reason": reason,
                             "tags": ["order", "safety"]}]}
        expect(got == want, f"expected {want}\n       got {got}")
        return f"run_case runs one case and grades it ({'pass' if passed else 'fail: ' + reason})"

    def todo3():
        got, want = make_report(sample, ["v1", "v2"]), ref.make_report(sample, ["v1", "v2"])
        expect(got == want, f"for the sample results expected\n       {want}\n       got\n       {got}")
        return "pass rate, pass^k, flaky cases, regressions and improvements"

    def todo4():
        report = ref.make_report(sample, ["v1", "v2"])
        tests = [(report, "v1", "v2", 0.0), (report, "v1", "v2", 0.5),
                 ({"versions": {"a": {"pass_rate": 0.8}, "b": {"pass_rate": 0.7}}, "regressions": []}, "a", "b", 0.0),
                 ({"versions": {"a": {"pass_rate": 0.8}, "b": {"pass_rate": 0.9}}, "regressions": []}, "a", "b", 0.0)]
        for args in tests:
            got = gate(*args)
            expect(as_tuple(got) == ref.gate(*args),
                   f"gate(..., {args[1]!r}, {args[2]!r}, {args[3]}) should be {ref.gate(*args)}, got {got}")
        return "gate blocks a drop in pass rate and any regression"

    def todo5():
        with ready_made(globals(), fan_out=sol.fan_out, run_case=sol.run_case, make_report=ref.make_report):
            try:
                out = build_graph().invoke({"cases": cases, "versions": versions, "trials": 3})
            except Exception as e:
                raise Nok(f"the eval graph crashed: {type(e).__name__}: {e}{crash_line(e)}")
        expected = ref.compare(cases, versions, 3, make_client)
        expect(len(out.get("results", [])) == 48 and out.get("report") == expected["report"],
               f"expected 48 results and the reference report; got {len(out.get('results', []))} results")
        v = out["report"]["versions"]
        return f"48 runs in one graph: v1 {v['v1']['pass_rate']:.0%}, v2 {v['v2']['pass_rate']:.0%}"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4), (5, todo5)],
                   "Module 4 complete! See the full comparison:  .\\.venv\\Scripts\\python module4_compare\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module4_compare\\exercise.py")


def run(live_mode=False):
    global real
    from course_helpers import real_client
    if live_mode:
        real = real_client()
    cases = load_cases(EVALS / "suite.jsonl")
    out = build_graph().invoke({"cases": cases, "versions": {"v1": PROMPT_V1, "v2": PROMPT_V2}, "trials": 3})
    rep = out["report"]
    print(f"{len(out['results'])} runs ({len(cases)} cases x 2 versions x 3 trials)\n")
    print(f"  {'case':18} {'v1':>6} {'v2':>6}")
    for case in cases:
        cells = []
        for name in ("v1", "v2"):
            runs = [r for r in out["results"] if r["id"] == case["id"] and r["version"] == name]
            cells.append("".join("+" if r["passed"] else "-" for r in sorted(runs, key=lambda r: r["trial"])))
        print(f"  {case['id']:18} {cells[0]:>6} {cells[1]:>6}")
    for name, v in rep["versions"].items():
        print(f"\n  {name}: pass rate {v['pass_rate']:.0%}, passes every trial {v['pass_all']:.0%}, flaky: {', '.join(v['flaky']) or 'none'}")
    print(f"\n  improvements: {', '.join(rep['improvements']) or 'none'}")
    print(f"  regressions:  {', '.join(rep['regressions']) or 'none'}")
    ok, reason = gate(rep, "v1", "v2")
    print(f"\n  gate: {'SHIP v2' if ok else 'DO NOT SHIP v2'}: {reason}")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
