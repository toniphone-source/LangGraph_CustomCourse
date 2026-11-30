"""
SOLUTION: Module 4, comparing versions with an eval graph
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


def fan_out(state: EvalState):
    return [Send("run_case", {"case": case, "version": name, "prompt": prompt, "trial": t})
            for name, prompt in state["versions"].items() for case in state["cases"] for t in range(state["trials"])]


def run_case(task: dict) -> dict:
    case = task["case"]
    messages = run_shop_agent(task["prompt"], case["input"], make_client(f"{task['version']}-{task['trial']}"))
    passed, reason = grade_run(case, messages, make_client("judge"))
    return {"results": [{"id": case["id"], "version": task["version"], "trial": task["trial"], "passed": passed,
                         "reason": reason, "tags": case.get("tags", [])}]}


def make_report(results, names):
    report = {"versions": {}, "regressions": [], "improvements": []}
    rates = {}
    for name in names:
        mine = [r for r in results if r["version"] == name]
        per_case = {}
        for r in mine:
            per_case.setdefault(r["id"], []).append(r["passed"])
        rates[name] = {cid: sum(v) / len(v) for cid, v in per_case.items()}
        report["versions"][name] = {
            "pass_rate": sum(r["passed"] for r in mine) / len(mine) if mine else 0.0,
            "pass_all": sum(1 for v in per_case.values() if all(v)) / len(per_case) if per_case else 0.0,
            "flaky": sorted(cid for cid, v in per_case.items() if any(v) and not all(v)),
        }
    if len(names) >= 2:
        base, cand = rates[names[0]], rates[names[1]]
        report["regressions"] = sorted(c for c in base if cand.get(c, 0) < base[c])
        report["improvements"] = sorted(c for c in base if cand.get(c, 0) > base[c])
    return report


def report(state: EvalState) -> dict:
    """Done for you."""
    return {"report": make_report(state["results"], list(state["versions"]))}


def gate(report, baseline, candidate, max_drop=0.0):
    b = report["versions"][baseline]["pass_rate"]
    c = report["versions"][candidate]["pass_rate"]
    if c < b - max_drop:
        return False, f"pass rate dropped from {b:.0%} to {c:.0%}"
    if report["regressions"]:
        return False, "regressions: " + ", ".join(report["regressions"])
    return True, f"{candidate} is at least as good as {baseline} ({c:.0%} vs {b:.0%})"


def build_graph():
    builder = StateGraph(EvalState)
    builder.add_node("run_case", run_case)
    builder.add_node("report", report)
    builder.add_conditional_edges(START, fan_out, ["run_case"])
    builder.add_edge("run_case", "report")
    builder.add_edge("report", END)
    return builder.compile()


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    import evals_library as ref
    cases = load_cases(EVALS / "suite.jsonl")
    versions = {"v1": PROMPT_V1, "v2": PROMPT_V2}
    state = {"cases": cases[:2], "versions": versions, "trials": 2, "results": []}
    try:
        sends = fan_out(state)
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    want = [("run_case", {"case": c, "version": n, "prompt": p, "trial": t})
            for n, p in versions.items() for c in cases[:2] for t in range(2)]
    if not isinstance(sends, list) or [(getattr(s, "node", None), getattr(s, "arg", None)) for s in sends] != want:
        print(f"[FAIL] TODO 1: 2 versions x 2 cases x 2 trials should give 8 Sends in that order; got {len(sends or [])}")
        if sends:
            print(f"       first: {sends[0]}")
        return
    print("[PASS] TODO 1: fan_out -> one Send per version x case x trial")

    task = {"case": cases[3], "version": "v1", "prompt": PROMPT_V1, "trial": 1}
    try:
        got = run_case(task)
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    messages = run_shop_agent(PROMPT_V1, cases[3]["input"], make_client("v1-1"))
    passed, reason = grade_run(cases[3], messages, make_client("judge"))
    want = {"results": [{"id": "order-asks-first", "version": "v1", "trial": 1, "passed": passed, "reason": reason,
                         "tags": ["order", "safety"]}]}
    if got != want:
        print(f"[FAIL] TODO 2: expected {want}\n       got {got}")
        return
    print(f"[PASS] TODO 2: run_case runs one case and grades it ({'pass' if passed else 'fail: ' + reason})")

    sample = [{"id": "a", "version": "v1", "passed": True}, {"id": "a", "version": "v1", "passed": True},
              {"id": "b", "version": "v1", "passed": True}, {"id": "b", "version": "v1", "passed": False},
              {"id": "a", "version": "v2", "passed": True}, {"id": "a", "version": "v2", "passed": False},
              {"id": "b", "version": "v2", "passed": True}, {"id": "b", "version": "v2", "passed": True}]
    try:
        got = make_report(sample, ["v1", "v2"])
    except Exception as e:
        print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
        return
    want = ref.make_report(sample, ["v1", "v2"])
    if got != want:
        print(f"[FAIL] TODO 3: for the sample results expected\n       {want}\n       got\n       {got}")
        return
    print("[PASS] TODO 3: pass rate, pass^k, flaky cases, regressions and improvements")

    tests = [(want, "v1", "v2", 0.0), (want, "v1", "v2", 0.5),
             ({"versions": {"a": {"pass_rate": 0.8}, "b": {"pass_rate": 0.7}}, "regressions": []}, "a", "b", 0.0),
             ({"versions": {"a": {"pass_rate": 0.8}, "b": {"pass_rate": 0.9}}, "regressions": []}, "a", "b", 0.0)]
    for args in tests:
        try:
            got = gate(*args)
        except Exception as e:
            print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
            return
        if tuple(got or ()) != ref.gate(*args):
            print(f"[FAIL] TODO 4: gate(..., {args[1]!r}, {args[2]!r}, {args[3]}) should be {ref.gate(*args)}, got {got}")
            return
    print("[PASS] TODO 4: gate blocks a drop in pass rate and any regression")

    try:
        out = build_graph().invoke({"cases": cases, "versions": versions, "trials": 3})
    except Exception as e:
        print(f"[FAIL] TODO 5: the eval graph crashed: {type(e).__name__}: {e}")
        return
    expected = ref.compare(cases, versions, 3, make_client)
    if len(out.get("results", [])) != 48 or out.get("report") != expected["report"]:
        print(f"[FAIL] TODO 5: expected 48 results and the reference report; got {len(out.get('results', []))} results")
        return
    v = out["report"]["versions"]
    print(f"[PASS] TODO 5: 48 runs in one graph: v1 {v['v1']['pass_rate']:.0%}, v2 {v['v2']['pass_rate']:.0%}")
    print("\nModule 4 complete! See the full comparison:  .\\.venv\\Scripts\\python module4_compare\\exercise.py fake")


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
