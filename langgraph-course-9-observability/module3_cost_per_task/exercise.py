"""
Module 3: Cost per task
    trace (Module 2) --summarize_run--> one row per task: cost, tokens, calls, errors, seconds, ok?
                                              |
                          logs/runs.jsonl  <--+  (one JSON line per task: the raw material for everything after)
                                              |
         group_by / cost_report --> per task type: tasks, total, average, p95
         cost_per_completed     --> what a SUCCESSFUL task really costs (failures still cost money)
         over_budget            --> which tasks to look at first

Self-check (free):                       .venv/Scripts/python module3_cost_per_task/exercise.py
Report on the eval (free, pretend):      .venv/Scripts/python module3_cost_per_task/exercise.py fake
With the real Claude (10 tasks, costs):  .venv/Scripts/python module3_cost_per_task/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import json
import math
from course_helpers import LOGS, grade
from obs_library import duration, run_traced   # Module 2, ready-made
# -----------------------------------------------------------------------------


# TODO 1: summarize_run(trace, case=None) -> one row for the task. trace[0] is the "run" span.
#   From the "llm" spans add up: cost, input_tokens, output_tokens, cache_read, cache_write (their attrs).
#   {"task_id": run attrs "task_id", "type": case["type"] if case else None,
#    "ok": grade(case, run attrs "answer") if case else None,
#    "cost": ..., "input_tokens": ..., "output_tokens": ..., "cache_read": ..., "cache_write": ...,
#    "llm_calls": number of llm spans, "tool_calls": number of tool spans,
#    "errors": number of tool spans whose attrs "ok" is False, "seconds": duration(run span)}
#   HINT: s["attrs"].get("cost", 0) is safe even when a span has no cost
def summarize_run(trace, case=None):
    pass


# TODO 2: percentile(values, p) -> the nearest-rank percentile: sort the values, take the one at position
#   ceil(p / 100 * n) - 1 (but never below 0). Empty list -> 0.0
#   EXAMPLE
#     percentile([5, 1, 4, 2, 3], 50) -> 3        percentile([5, 1, 4, 2, 3], 95) -> 5      percentile([7], 10) -> 7
#   (p50 = the typical task, p95 = the expensive tail: 1 task in 20 costs at least this much)
def percentile(values, p):
    pass


# TODO 3: group_by(rows, key) -> {value: [rows with that value]}, in the order values first appear
#   EXAMPLE  group_by(rows, "type") -> {"order": [...], "product": [...], ...}
def group_by(rows, key):
    pass


# TODO 4: cost_report(rows, key) -> {value: {"tasks": n, "total": $, "average": $, "p95": $}} per group
#   (use group_by and percentile on the rows' "cost")
def cost_report(rows, key):
    pass


# TODO 5: cost_per_completed(rows) -> total cost of ALL rows / number of rows with ok True
#   (failed tasks still cost money, so they make every success more expensive). No successes -> float("inf")
#   EXAMPLE  4 tasks of $0.01, 3 ok -> 0.04 / 3 = 0.01333...
def cost_per_completed(rows):
    pass


# TODO 6: over_budget(rows, limit) -> the task_ids whose cost is above limit, most expensive first
def over_budget(rows, limit):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    import obs_library as ref
    from course_helpers import EVAL_CASES, SimClaude, use_fake_clock
    use_fake_clock()
    client = SimClaude()
    traces = []
    for case in EVAL_CASES:
        _, trace = run_traced(client, case["question"], task_id=case["id"])
        traces.append((trace, case))
    try:
        rows = [summarize_run(t, c) for t, c in traces]
        no_case = summarize_run(traces[0][0])
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    want = [ref.summarize_run(t, c) for t, c in traces]
    if rows != want or no_case != ref.summarize_run(traces[0][0]):
        bad = next((i for i, (a, b) in enumerate(zip(rows, want)) if a != b), 0)
        print(f"[FAIL] TODO 1: for {want[bad]['task_id']} expected\n       {want[bad]}\n       got\n       {rows[bad]}")
        return
    print(f"[PASS] TODO 1: {len(rows)} tasks summarized (e.g. {rows[6]['task_id']}: ${rows[6]['cost']:.5f}, "
          f"{rows[6]['llm_calls']} Claude calls, {rows[6]['tool_calls']} tools, {rows[6]['seconds']:.2f}s)")

    tests = [(([5, 1, 4, 2, 3], 50), 3), (([5, 1, 4, 2, 3], 95), 5), (([7], 10), 7), (([], 50), 0.0),
             ((list(range(1, 101)), 95), 95), ((list(range(1, 101)), 1), 1)]
    for args, want in tests:
        try:
            got = percentile(*args)
        except Exception as e:
            print(f"[FAIL] TODO 2: percentile crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 2: percentile({args[0] if len(args[0]) < 8 else '1..100'}, {args[1]}) should be {want}, got {got}")
            return
    print("[PASS] TODO 2: percentile (nearest rank)")

    try:
        groups = group_by(rows, "type")
    except Exception as e:
        print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
        return
    if groups != ref.group_by(rows, "type") or list(groups) != list(ref.group_by(rows, "type")):
        print(f"[FAIL] TODO 3: expected groups {list(ref.group_by(rows, 'type'))} in that order")
        return
    print(f"[PASS] TODO 3: group_by -> {', '.join(f'{k} ({len(v)})' for k, v in groups.items())}")

    try:
        report = cost_report(rows, "type")
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    want = {}
    for k, g in ref.group_by(rows, "type").items():
        costs = [r["cost"] for r in g]
        want[k] = {"tasks": len(g), "total": sum(costs), "average": sum(costs) / len(costs), "p95": ref.percentile(costs, 95)}
    if report != want:
        print(f"[FAIL] TODO 4: expected {want}\n       got {report}")
        return
    print("[PASS] TODO 4: cost_report per task type")

    sample = [{"ok": True, "cost": 0.01}, {"ok": True, "cost": 0.01}, {"ok": False, "cost": 0.01}, {"ok": True, "cost": 0.01}]
    try:
        got = (cost_per_completed(sample), cost_per_completed([{"ok": False, "cost": 0.02}]))
    except Exception as e:
        print(f"[FAIL] TODO 5 crashed: {type(e).__name__}: {e}")
        return
    if abs(got[0] - 0.04 / 3) > 1e-12 or got[1] != float("inf"):
        print(f"[FAIL] TODO 5: expected 0.01333... and inf, got {got}")
        return
    print("[PASS] TODO 5: cost_per_completed (a failure makes every success more expensive)")

    limit = ref.percentile([r["cost"] for r in rows], 70)
    try:
        got = over_budget(rows, limit)
    except Exception as e:
        print(f"[FAIL] TODO 6 crashed: {type(e).__name__}: {e}")
        return
    want = [r["task_id"] for r in sorted(rows, key=lambda r: r["cost"], reverse=True) if r["cost"] > limit]
    if got != want:
        print(f"[FAIL] TODO 6: expected {want}, got {got}")
        return
    print(f"[PASS] TODO 6: over budget (${limit:.5f}): {', '.join(got)}")
    print("\nModule 3 complete! The full report:  .\\.venv\\Scripts\\python module3_cost_per_task\\exercise.py fake")


def run(live_mode=False):
    from course_helpers import EVAL_CASES, SimClaude, real_client, use_fake_clock
    use_fake_clock()
    client = real_client() if live_mode else SimClaude()
    rows = []
    for case in EVAL_CASES:
        _, trace = run_traced(client, case["question"], task_id=case["id"])
        rows.append(summarize_run(trace, case))
    LOGS.mkdir(exist_ok=True)
    path = LOGS / "module3_runs.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} tasks, logged to {path.relative_to(LOGS.parent)}\n")
    print(f"  {'task':16} {'type':8} {'ok':3} {'calls':>5} {'tools':>5} {'seconds':>7} {'cost':>9}")
    for r in rows:
        print(f"  {r['task_id']:16} {r['type']:8} {'yes' if r['ok'] else 'NO':3} {r['llm_calls']:5} {r['tool_calls']:5} "
              f"{r['seconds']:7.2f} ${r['cost']:.5f}")
    print(f"\n  {'type':8} {'tasks':>5} {'total':>9} {'average':>9} {'p95':>9}")
    for k, v in cost_report(rows, "type").items():
        print(f"  {k:8} {v['tasks']:5} ${v['total']:.5f} ${v['average']:.5f} ${v['p95']:.5f}")
    print(f"\n  cost per completed task: ${cost_per_completed(rows):.5f}")
    limit = 2 * percentile([r["cost"] for r in rows], 50)
    print(f"  over budget (2x the median, ${limit:.5f}): {', '.join(over_budget(rows, limit)) or 'none'}")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
