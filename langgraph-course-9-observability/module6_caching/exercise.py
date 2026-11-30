"""
Module 6: Cutting cost 1, caching and lean context
    every call sends:  [ tools | system prompt ] [ the conversation so far ......... ]
                       |___ the same every time ____|  |___ grows every step ___|
                              cache it: read at 5% of the input price on Opus 5.5

    A: no cache                          everything at full input price
    B: cache on, but the system prompt   writes a NEW cache entry on every call (1.25x!) and never reads one
       contains the current time
    C: cache on, stable prompt           one write, then cheap reads
    D: C + a lean search tool            less tool output to carry through the rest of the loop

Self-check (free):                          .venv/Scripts/python module6_caching/exercise.py
Compare A-D (free, pretend Claude):         .venv/Scripts/python module6_caching/exercise.py fake
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import json
from course_helpers import SUPPORT_SYSTEM, clock
from obs_library import run_eval, scorecard   # Modules 2-3, ready-made: run the eval with a config, score it


def timestamped_system():
    """The prompt as it was first written: 'it's useful for Claude to know the time', they said."""
    return SUPPORT_SYSTEM + f"\nCurrent time: {clock().now():.3f}"


CONFIG_A = {"system": timestamped_system, "toolset": "fat", "cache": False}
CONFIG_B = {"system": timestamped_system, "toolset": "fat", "cache": True}
# -----------------------------------------------------------------------------


# TODO 1: prefix_changes(requests) -> for each request after the first, which parts of the CACHEABLE prefix
#   differ from the previous request: a list of lists, e.g. [["system"], ["system"], []]
#   The parts to compare, in this order: "model", "tools", "system" (request["model"], request.get("tools"),
#   request.get("system")). Compare them as json.dumps(..., sort_keys=True) so dict key order doesn't matter.
#   This is how you find a cache-breaker: anything that changes here makes the cache miss.
def prefix_changes(requests):
    pass


# TODO 2: cache_stats(rows) -> from Module 3 rows: {"cache_read": total, "cache_write": total,
#   "uncached": total of "input_tokens", "hit_rate": cache_read / (cache_read + cache_write + uncached)} (0.0 if no tokens)
def cache_stats(rows):
    pass


# TODO 3: CONFIG_C: like CONFIG_B, but with a system prompt that is the SAME on every call: SUPPORT_SYSTEM.
#   (The time doesn't help answer any question here. If a task really needs it, put it in the user message,
#   AFTER the cached prefix.)
#   CONFIG_D: like CONFIG_C, but "toolset": "lean" (a search tool that returns only matching products,
#   instead of the whole catalog).
CONFIG_C = {}
CONFIG_D = {}


# TODO 4: tool_output_tokens(trace) -> about how many tokens the tools returned: the sum of the tool spans'
#   attrs "chars" (0 when missing), // 4. Every one of those tokens is sent again on every later call of the run.
def tool_output_tokens(trace):
    pass


# TODO 5: saving(before, after) -> the share saved going from cost `before` to cost `after`: 1 - after / before
#   EXAMPLE  saving(0.02, 0.015) -> 0.25   (25% cheaper; a negative number means it got MORE expensive)
def saving(before, after):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def measure(config):
    from course_helpers import EVAL_CASES, SimClaude, use_fake_clock
    from obs_library import run_traced, summarize_run
    use_fake_clock()
    client = SimClaude()
    rows, traces = [], []
    for case in EVAL_CASES:
        _, trace = run_traced(client, case["question"], config, task_id=case["id"])
        rows.append(summarize_run(trace, case))
        traces.append(trace)
    return client, rows, traces


def check():
    import obs_library as ref
    client_b, rows_b, traces_b = measure(CONFIG_B)
    try:
        changes = prefix_changes(client_b.requests[:4])
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if changes != [["system"], ["system"], ["system"]]:
        print(f"[FAIL] TODO 1: with the timestamped prompt every call should change 'system': expected"
              f" [['system'], ['system'], ['system']], got {changes}")
        return
    mixed = [{"model": "a", "tools": [{"x": 1, "y": 2}], "system": "s"}, {"model": "a", "tools": [{"y": 2, "x": 1}], "system": "s"},
             {"model": "b", "tools": [], "system": "s"}]
    if prefix_changes(mixed) != [[], ["model", "tools"]]:
        print(f"[FAIL] TODO 1: expected [[], ['model', 'tools']] for the mixed example, got {prefix_changes(mixed)}")
        return
    print("[PASS] TODO 1: prefix_changes finds the cache-breaker: 'system' changes on every call")

    try:
        got = cache_stats(rows_b)
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    if got != ref.cache_stats(rows_b) or cache_stats([]) != {"cache_read": 0, "cache_write": 0, "uncached": 0, "hit_rate": 0.0}:
        print(f"[FAIL] TODO 2: expected {ref.cache_stats(rows_b)}\n       got {got}")
        return
    print(f"[PASS] TODO 2: config B: {got['cache_write']} tokens written to the cache, {got['cache_read']} read: hit rate {got['hit_rate']:.0%}")

    if not (isinstance(CONFIG_C, dict) and CONFIG_C.get("system") == SUPPORT_SYSTEM and CONFIG_C.get("cache") is True
            and CONFIG_C.get("toolset") == "fat" and CONFIG_D.get("toolset") == "lean" and CONFIG_D.get("cache") is True
            and CONFIG_D.get("system") == SUPPORT_SYSTEM):
        print("[FAIL] TODO 3: CONFIG_C = cache on + system SUPPORT_SYSTEM + fat tools; CONFIG_D = the same with toolset 'lean'")
        return
    client_c, rows_c, traces_c = measure(CONFIG_C)
    client_d, rows_d, traces_d = measure(CONFIG_D)
    hit_c = ref.cache_stats(rows_c)["hit_rate"]
    if prefix_changes(client_c.requests)[:3] != [[], [], []] or hit_c < 0.5:
        print(f"[FAIL] TODO 3: with CONFIG_C the prefix should never change and the hit rate should be high; got {hit_c:.0%}")
        return
    print(f"[PASS] TODO 3: config C: the prefix never changes, hit rate {hit_c:.0%}")

    product = next(i for i, r in enumerate(rows_c) if r["task_id"] == "product-grinder")
    try:
        fat, lean = tool_output_tokens(traces_c[product]), tool_output_tokens(traces_d[product])
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    want = (sum(s["attrs"].get("chars", 0) for s in traces_c[product] if s["kind"] == "tool") // 4,
            sum(s["attrs"].get("chars", 0) for s in traces_d[product] if s["kind"] == "tool") // 4)
    if (fat, lean) != want:
        print(f"[FAIL] TODO 4: expected {want}, got {(fat, lean)}")
        return
    print(f"[PASS] TODO 4: 'How much is the hand grinder?': {fat} tool tokens with the fat search, {lean} with the lean one")

    try:
        got = (saving(0.02, 0.015), saving(0.02, 0.025))
    except Exception as e:
        print(f"[FAIL] TODO 5 crashed: {type(e).__name__}: {e}")
        return
    if abs(got[0] - 0.25) > 1e-9 or abs(got[1] + 0.25) > 1e-9:
        print(f"[FAIL] TODO 5: expected 0.25 and -0.25, got {got}")
        return
    a = ref.scorecard(measure(CONFIG_A)[1])["cost_per_task"]
    d = ref.scorecard(rows_d)["cost_per_task"]
    print(f"[PASS] TODO 5: A -> D saves {saving(a, d):.0%} per task (${a:.5f} -> ${d:.5f}), with the same answers")
    print("\nModule 6 complete! The full comparison:  .\\.venv\\Scripts\\python module6_caching\\exercise.py fake")


def run():
    import obs_library as ref
    print(f"  {'config':40} {'pass':>5} {'$/task':>9} {'hit rate':>8} {'written':>8} {'read':>7} {'tool tok':>8}")
    base = None
    for name, config in (("A: no cache", CONFIG_A), ("B: cache on, time in the prompt", CONFIG_B),
                         ("C: cache on, stable prompt", CONFIG_C), ("D: C + lean search tool", CONFIG_D)):
        _, rows, traces = measure(config)
        s, c = ref.scorecard(rows), cache_stats(rows)
        base = base or s["cost_per_task"]
        tool_tok = sum(tool_output_tokens(t) for t in traces)
        print(f"  {name:40} {s['pass_rate']:5.0%} ${s['cost_per_task']:.5f} {c['hit_rate']:8.0%} {c['cache_write']:8} "
              f"{c['cache_read']:7} {tool_tok:8}   {saving(base, s['cost_per_task']):+.0%} vs A")
    short = {"system": "You help customers of a coffee shop.", "toolset": "lean", "cache": True}
    c = cache_stats(measure(short)[1])
    print(f"\n  A short prompt with cache on: {c['cache_write']} tokens written, {c['cache_read']} read. Prefixes under"
          f" 512 tokens are never cached\n  on these models, and the API doesn't tell you: only the usage numbers do.")


if __name__ == "__main__":
    if "fake" in sys.argv[1:] or "live" in sys.argv[1:]:
        run()
    else:
        check()
