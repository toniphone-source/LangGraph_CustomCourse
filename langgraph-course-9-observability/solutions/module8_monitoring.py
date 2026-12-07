"""
SOLUTION: Module 8, monitoring and alerts
    logs/week.jsonl  (one row per task, 7 days of traffic, the Module 3 format + "day")
          |
          v  daily()
    per day: tasks, cost, cost per task, failure rate, p95 seconds, cache hit rate
          |
          v  alerts()  each day against the MEDIAN of the days before it
    "2026-11-22: cost per task $0.00916 is 3.0x the usual"   ...  -> logs/dashboard.html

Self-check (free):                .venv/Scripts/python module8_monitoring/exercise.py
Dashboard + alerts (free):        .venv/Scripts/python module8_monitoring/exercise.py fake
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import html
import json
from course_helpers import LOGS
from obs_library import cache_stats, group_by, percentile   # Modules 3 and 6, ready-made

WEEK = LOGS / "week.jsonl"
# -----------------------------------------------------------------------------


def load_runs(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def daily(rows):
    days = {}
    for day, group in group_by(rows, "day").items():
        cost = sum(r["cost"] for r in group)
        days[day] = {"tasks": len(group), "cost": cost, "cost_per_task": cost / len(group),
                     "failure_rate": sum(1 for r in group if not r["ok"]) / len(group),
                     "p95_seconds": percentile([r["seconds"] for r in group], 95),
                     "hit_rate": cache_stats(group)["hit_rate"]}
    return days


def alerts(days, factor=1.5, max_failure_rate=0.05, min_history=3):
    out, names = [], list(days)
    for i, day in enumerate(names):
        before = [days[d] for d in names[:i]]
        d = days[day]
        if d["failure_rate"] > max_failure_rate:
            failed = f"{day}: {d['failure_rate']:.0%} of tasks failed"
        else:
            failed = None
        if len(before) < min_history:
            if failed:
                out.append(failed)
            continue
        usual = {k: percentile([b[k] for b in before], 50) for k in ("cost_per_task", "p95_seconds", "hit_rate")}
        if d["cost_per_task"] > factor * usual["cost_per_task"]:
            out.append(f"{day}: cost per task ${d['cost_per_task']:.5f} is {d['cost_per_task'] / usual['cost_per_task']:.1f}x the usual")
        if d["p95_seconds"] > factor * usual["p95_seconds"]:
            out.append(f"{day}: p95 latency {d['p95_seconds']:.1f}s is {d['p95_seconds'] / usual['p95_seconds']:.1f}x the usual")
        if failed:
            out.append(failed)
        if d["hit_rate"] < usual["hit_rate"] - 0.2:
            out.append(f"{day}: cache hit rate fell to {d['hit_rate']:.0%} (usually {usual['hit_rate']:.0%})")
    return out


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def render_dashboard(days, found, path):
    """A small self-contained HTML page with one bar chart per metric (done for you)."""
    charts = [("Cost per task ($)", "cost_per_task", lambda v: f"${v:.4f}"), ("p95 latency (s)", "p95_seconds", lambda v: f"{v:.1f}s"),
              ("Failed tasks", "failure_rate", lambda v: f"{v:.0%}"), ("Cache hit rate", "hit_rate", lambda v: f"{v:.0%}")]
    parts = []
    for title, key, fmt in charts:
        top = max(d[key] for d in days.values()) or 1
        bars = "".join(f'<div class="row"><span>{html.escape(day[5:])}</span><div class="bar" style="width:{d[key] / top * 100:.1f}%"></div>'
                       f'<b>{fmt(d[key])}</b></div>' for day, d in days.items())
        parts.append(f'<section><h2>{title}</h2>{bars}</section>')
    items = "".join(f"<li>{html.escape(a)}</li>" for a in found) or "<li>No alerts.</li>"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Support agent dashboard</title><style>
:root {{ --bg:#f7f6f2; --card:#fff; --text:#1d1d1b; --muted:#66645e; --bar:#2f6f5e; --alert:#9a3b1c; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#161715; --card:#1f201e; --text:#ecebe6; --muted:#a3a19a; --bar:#6cc3a6; --alert:#f0a07a; }} }}
body {{ margin:0; padding:24px 16px; background:var(--bg); color:var(--text); font:15px/1.5 system-ui, sans-serif; }}
main {{ max-width:900px; margin:0 auto; }} h1 {{ margin:0 0 4px; }} p {{ color:var(--muted); margin:0 0 20px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:16px; }}
section {{ background:var(--card); border-radius:12px; padding:14px 16px; }} h2 {{ font-size:15px; margin:0 0 10px; }}
.row {{ display:grid; grid-template-columns:44px 1fr 64px; align-items:center; gap:8px; margin:4px 0; font-size:13px; }}
.row span {{ color:var(--muted); }} .bar {{ height:12px; background:var(--bar); border-radius:3px; min-width:2px; }}
.row b {{ font-weight:600; text-align:right; }} ul.alerts {{ color:var(--alert); background:var(--card); border-radius:12px; padding:14px 32px; }}
</style></head><body><main><h1>Support agent: the last {len(days)} days</h1>
<p>{sum(d['tasks'] for d in days.values())} tasks, ${sum(d['cost'] for d in days.values()):.4f} in total.</p>
<h2>Alerts</h2><ul class="alerts">{items}</ul><div class="grid">{''.join(parts)}</div></main></body></html>"""
    pathlib.Path(path).write_text(page, encoding="utf-8")


def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    import obs_library as ref
    from course_helpers import expect, run_todo_tests
    rows = ref.load_runs(WEEK)
    want_days = {}
    for day, g in ref.group_by(rows, "day").items():
        cost = sum(r["cost"] for r in g)
        want_days[day] = {"tasks": len(g), "cost": cost, "cost_per_task": cost / len(g),
                          "failure_rate": sum(1 for r in g if not r["ok"]) / len(g),
                          "p95_seconds": ref.percentile([r["seconds"] for r in g], 95), "hit_rate": ref.cache_stats(g)["hit_rate"]}

    def todo1():
        got = load_runs(WEEK)
        expect(got == rows, f"expected {len(rows)} rows (dicts) from logs/week.jsonl, got {len(got or [])}")
        return f"{len(got)} task rows over 7 days"

    def todo2():
        days = daily(rows)
        if days != want_days:
            bad = next((d for d in want_days if (days or {}).get(d) != want_days[d]), None)
            expect(False, f"for {bad} expected\n       {want_days[bad]}\n       got {(days or {}).get(bad)}" if bad
                   else f"expected the days {list(want_days)} in that order, got {list(days or {})}")
        return "daily metrics for 7 days"

    def todo3():
        got = alerts(want_days)
        expected = []
        names = list(want_days)
        for i, day in enumerate(names):
            before, d = [want_days[x] for x in names[:i]], want_days[day]
            if len(before) < 3:
                if d["failure_rate"] > 0.05:
                    expected.append(f"{day}: {d['failure_rate']:.0%} of tasks failed")
                continue
            u = {k: ref.percentile([b[k] for b in before], 50) for k in ("cost_per_task", "p95_seconds", "hit_rate")}
            if d["cost_per_task"] > 1.5 * u["cost_per_task"]:
                expected.append(f"{day}: cost per task ${d['cost_per_task']:.5f} is {d['cost_per_task'] / u['cost_per_task']:.1f}x the usual")
            if d["p95_seconds"] > 1.5 * u["p95_seconds"]:
                expected.append(f"{day}: p95 latency {d['p95_seconds']:.1f}s is {d['p95_seconds'] / u['p95_seconds']:.1f}x the usual")
            if d["failure_rate"] > 0.05:
                expected.append(f"{day}: {d['failure_rate']:.0%} of tasks failed")
            if d["hit_rate"] < u["hit_rate"] - 0.2:
                expected.append(f"{day}: cache hit rate fell to {d['hit_rate']:.0%} (usually {u['hit_rate']:.0%})")
        expect(got == expected, "expected these alerts:\n         " + "\n         ".join(expected) +
               "\n       got:\n         " + "\n         ".join(got or ["(none)"]))
        return f"{len(got)} alerts, on the two days something went wrong:\n         " + "\n         ".join(got)

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3)],
                   "Module 8 complete! Open the dashboard:  .\\.venv\\Scripts\\python module8_monitoring\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module8_monitoring\\exercise.py")


def run():
    rows = load_runs(WEEK)
    days = daily(rows)
    found = alerts(days)
    print(f"  {'day':10} {'tasks':>5} {'$/task':>9} {'failed':>6} {'p95 s':>6} {'cache':>6}")
    for day, d in days.items():
        print(f"  {day:10} {d['tasks']:5} ${d['cost_per_task']:.5f} {d['failure_rate']:6.0%} {d['p95_seconds']:6.1f} {d['hit_rate']:6.0%}")
    print("\n  alerts:\n    " + "\n    ".join(found or ["none"]))
    out = LOGS / "dashboard.html"
    render_dashboard(days, found, out)
    print(f"\n  dashboard: file:///{out.as_posix()}")
    print("  Day 22: a deploy put the time back into the system prompt. Day 23: a new web form sends '#1042' and the")
    print("  order system got slow. Modules 5 and 6 tell you how to find the cause of each.")


if __name__ == "__main__":
    if "fake" in sys.argv[1:] or "live" in sys.argv[1:]:
        run()
    else:
        check()
