"""
Module 4: Where the time goes
    run  |##################################################|  5.5 s
      llm   |#########|        |###################|             time in Claude (thinking + writing)
      tools           |###|                                  time in tools
      other                                                  everything else (your code, the network, ...)

    covered_seconds() counts time once even when spans overlap (tools running side by side),
    so llm + tools + other = total.

Self-check (free):                         .venv/Scripts/python module4_latency/exercise.py
Latency report (free, pretend Claude):     .venv/Scripts/python module4_latency/exercise.py fake
With the real Claude (real seconds):       .venv/Scripts/python module4_latency/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
from obs_library import duration, group_by, percentile, run_traced, summarize_run   # Modules 2-3, ready-made
# -----------------------------------------------------------------------------


# TODO 1: children(trace, span) -> the spans whose "parent" is span["id"], in trace order
def children(trace, span):
    pass


# TODO 2: covered_seconds(spans) -> how much clock time the spans cover together, overlaps counted ONCE.
#   Sort by start. Walk through them keeping `end` = the furthest end so far:
#     - a span that starts at or after `end` -> add its whole length, end = its end
#     - a span that starts before `end` but ends after it -> add only (its end - end), end = its end
#     - a span inside what's covered -> add nothing
#   EXAMPLE  spans [0-2], [1-3], [5-6]  -> 2 + 1 + 1 = 4.0      (each span is a dict with "start" and "end")
def covered_seconds(spans):
    pass


# TODO 3: breakdown(trace) -> {"total": run seconds, "llm": seconds covered by llm spans,
#                              "tools": seconds covered by tool spans, "other": total - llm - tools}
#   (trace[0] is the run span; use duration() and covered_seconds())
def breakdown(trace):
    pass


# TODO 4: slowest(trace, kind, n=3) -> [(name, seconds), ...] for the n longest spans of that kind, longest first
def slowest(trace, kind, n=3):
    pass


# TODO 5: parallel_saving(trace) -> seconds you'd save by running each "tools" node's tool calls side by side.
#   For every node span named "tools" with 2 or more tool children: (sum of their durations) - (the longest one).
#   EXAMPLE  a tools node with lookup_order 0.35 s and get_policy 0.20 s -> 0.55 - 0.35 = 0.20 s saved
def parallel_saving(trace):
    pass


# TODO 6: latency_by_type(rows) -> {type: {"p50": seconds, "p95": seconds}} from Module 3 rows ("type", "seconds")
#   (group_by and percentile are ready-made)
def latency_by_type(rows):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    import obs_library as ref
    from course_helpers import EVAL_CASES, SimClaude, use_fake_clock
    use_fake_clock()
    _, trace = run_traced(SimClaude(), "Where is order 1043 and can I return it if I don't like it?", task_id="t")
    try:
        got = [s["id"] for s in children(trace, trace[0])]
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if got != [s["id"] for s in ref.children(trace, trace[0])]:
        print(f"[FAIL] TODO 1: the run's children are spans {[s['id'] for s in ref.children(trace, trace[0])]}, got {got}")
        return
    print(f"[PASS] TODO 1: children -> the run span has {len(got)} children (agent, tools, agent)")

    tests = [([(0, 2), (1, 3), (5, 6)], 4.0), ([(0, 10), (2, 3), (4, 5)], 10.0), ([(3, 4), (0, 1)], 2.0), ([], 0.0),
             ([(0, 2), (2, 3)], 3.0)]
    for pairs, want in tests:
        try:
            got = covered_seconds([{"start": a, "end": b} for a, b in pairs])
        except Exception as e:
            print(f"[FAIL] TODO 2: covered_seconds({pairs}) crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 2: covered_seconds({pairs}) should be {want}, got {got}")
            return
    print("[PASS] TODO 2: covered_seconds counts overlapping time once")

    use_fake_clock()
    _, par = run_traced(SimClaude(), "Where is order 1043 and can I return it if I don't like it?", {"parallel_tools": True})
    for t in (trace, par):
        try:
            got = breakdown(t)
        except Exception as e:
            print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
            return
        want = ref.breakdown(t)
        if not isinstance(got, dict) or set(got) != set(want) or any(abs(got[k] - want[k]) > 1e-9 for k in want):
            print(f"[FAIL] TODO 3: expected {want}\n       got {got}")
            return
    print(f"[PASS] TODO 3: breakdown: llm {want['llm']:.2f}s, tools {want['tools']:.2f}s of {want['total']:.2f}s "
          f"(tools side by side: overlap counted once)")

    try:
        got = slowest(trace, "tool", 2)
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    want = [(s["name"], ref.duration(s)) for s in sorted((s for s in trace if s["kind"] == "tool"), key=ref.duration, reverse=True)[:2]]
    if got != want:
        print(f"[FAIL] TODO 4: expected {want}, got {got}")
        return
    print(f"[PASS] TODO 4: slowest tools: {', '.join(f'{n} {s:.2f}s' for n, s in got)}")

    try:
        got = (parallel_saving(trace), parallel_saving(par))
    except Exception as e:
        print(f"[FAIL] TODO 5 crashed: {type(e).__name__}: {e}")
        return
    if abs(got[0] - ref.parallel_saving(trace)) > 1e-9 or abs(got[1] - ref.parallel_saving(par)) > 1e-9:
        print(f"[FAIL] TODO 5: expected {ref.parallel_saving(trace):.2f}s, got {got[0]}")
        return
    print(f"[PASS] TODO 5: running the two tools side by side saves {got[0]:.2f}s per run")

    use_fake_clock()
    client = SimClaude()
    rows = []
    for case in EVAL_CASES:
        _, t = run_traced(client, case["question"], task_id=case["id"])
        rows.append(summarize_run(t, case))
    try:
        got = latency_by_type(rows)
    except Exception as e:
        print(f"[FAIL] TODO 6 crashed: {type(e).__name__}: {e}")
        return
    want = {t: {"p50": ref.percentile([r["seconds"] for r in g], 50), "p95": ref.percentile([r["seconds"] for r in g], 95)}
            for t, g in ref.group_by(rows, "type").items()}
    if got != want:
        print(f"[FAIL] TODO 6: expected {want}\n       got {got}")
        return
    print("[PASS] TODO 6: latency_by_type (p50 and p95 per task type)")
    print("\nModule 4 complete! The latency report:  .\\.venv\\Scripts\\python module4_latency\\exercise.py fake")


def run(live_mode=False):
    from course_helpers import EVAL_CASES, SimClaude, real_client, use_fake_clock
    for parallel in (False, True):
        use_fake_clock()
        client = real_client() if live_mode else SimClaude()
        rows, parts, saving, first_token = [], {"llm": 0.0, "tools": 0.0, "other": 0.0, "total": 0.0}, 0.0, 0.0
        for case in EVAL_CASES:
            _, t = run_traced(client, case["question"], {"parallel_tools": parallel}, task_id=case["id"])
            rows.append(summarize_run(t, case))
            for k, v in breakdown(t).items():
                parts[k] += v
            saving += parallel_saving(t)
            first_token += sum(s["attrs"].get("ttft") or 0 for s in t if s["kind"] == "llm")
        print(f"\nTools {'side by side' if parallel else 'one after another'}: {parts['total']:.1f}s for {len(rows)} tasks")
        print(f"  in Claude {parts['llm'] / parts['total']:.0%} (of which waiting for the first token: "
              f"{first_token / max(parts['llm'], 1e-9):.0%}), in tools {parts['tools'] / parts['total']:.0%}, "
              f"other {parts['other'] / parts['total']:.0%}")
        if not parallel:
            print(f"  running tools side by side could save {saving:.2f}s in total")
        for typ, v in latency_by_type(rows).items():
            print(f"    {typ:8} p50 {v['p50']:5.2f}s   p95 {v['p95']:5.2f}s")
    print("\n(These are pretend timings on a fake clock. In live mode they're real, and they vary from run to run.)")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
