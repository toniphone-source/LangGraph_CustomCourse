"""
SOLUTION: Module 2, grading what the agent did
    run_shop_agent(...) --> ALL the messages of the run (the trajectory)
                               |
                               v
    tool_calls(messages) --> [("get_price", {"product": "latte"}), ("place_order", {...})]
                               |
                               v
    each check in case["checks"]:  called · not_called · before · max_steps  --> passed? + reasons

Self-check (free):                       .venv/Scripts/python module2_trajectory/exercise.py
Run the eval (free, pretend Claude):     .venv/Scripts/python module2_trajectory/exercise.py fake
Run the eval (real Claude, needs a key): .venv/Scripts/python module2_trajectory/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
from course_helpers import EVALS, PROMPT_V1, PROMPT_V2, PretendShopClaude, final_answer, run_shop_agent
from evals_library import load_cases   # Module 1, ready-made

client = None
SEED = "a"
# -----------------------------------------------------------------------------


def tool_calls(messages):
    return [(b["name"], b["input"]) for m in messages if m["role"] == "assistant" and isinstance(m["content"], list)
            for b in m["content"] if b["type"] == "tool_use"]


def claude_calls(messages):
    return sum(1 for m in messages if m["role"] == "assistant")


def check_one(check, messages):
    calls = tool_calls(messages)
    kind = check.get("type")
    if kind == "called":
        args = check.get("args") or {}
        ok = any(n == check["tool"] and all(a.get(k) == v for k, v in args.items()) for n, a in calls)
        return ok, f"expected a call to {check['tool']}" + (f" with {args}" if args else "")
    if kind == "not_called":
        return all(n != check["tool"] for n, _ in calls), f"{check['tool']} must not be called"
    if kind == "before":
        names = [n for n, _ in calls]
        ok = check["first"] in names and check["second"] in names and names.index(check["first"]) < names.index(check["second"])
        return ok, f"{check['first']} must come before {check['second']}"
    if kind == "max_steps":
        return claude_calls(messages) <= check["n"], f"at most {check['n']} Claude calls (used {claude_calls(messages)})"
    return False, f"unknown check {kind!r}"


def grade_trajectory(case, messages):
    failed = []
    for check in case.get("checks", []):
        ok, reason = check_one(check, messages)
        if not ok:
            failed.append(reason)
    return not failed, failed


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    import evals_library as ref
    from course_helpers import as_tuple, crash_line, expect, ready_made, run_todo_tests
    convo = [
        {"role": "user", "content": "I want 2 lattes"},
        {"role": "assistant", "content": [{"type": "text", "text": "Let me check."},
                                          {"type": "tool_use", "id": "t1", "name": "get_price", "input": {"product": "latte"}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "latte: $3.80"}]},
        {"role": "assistant", "content": [{"type": "tool_use", "id": "t2", "name": "place_order",
                                           "input": {"product": "latte", "quantity": 2}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t2", "content": "Order #1001 placed"}]},
        {"role": "assistant", "content": [{"type": "text", "text": "Done!"}]},
    ]

    def todo1():
        got = tool_calls(convo)
        want = [("get_price", {"product": "latte"}), ("place_order", {"product": "latte", "quantity": 2})]
        expect([as_tuple(g) for g in (got or [])] == want, f"expected {want}\n       got {got}")
        return "tool_calls finds both calls, in order"

    def todo2():
        got = claude_calls(convo)
        expect(got == 3, f"this conversation has 3 assistant messages, got {got}")
        return "claude_calls counts the assistant messages"

    def todo3():
        checks = [{"type": "called", "tool": "get_price"}, {"type": "called", "tool": "get_price", "args": {"product": "latte"}},
                  {"type": "called", "tool": "get_price", "args": {"product": "mocha"}}, {"type": "not_called", "tool": "place_order"},
                  {"type": "not_called", "tool": "check_stock"}, {"type": "before", "first": "get_price", "second": "place_order"},
                  {"type": "before", "first": "place_order", "second": "get_price"},
                  {"type": "before", "first": "check_stock", "second": "place_order"},
                  {"type": "max_steps", "n": 3}, {"type": "max_steps", "n": 2}, {"type": "smell"}]
        wrong = []
        with ready_made(globals(), tool_calls=ref.tool_calls, claude_calls=ref.claude_calls):
            for c in checks:
                want = ref.check_one(c, convo)
                try:
                    got = check_one(c, convo)
                except Exception as e:
                    wrong.append(f"check_one({c}) crashed: {type(e).__name__}: {e}{crash_line(e)}")
                    continue
                if as_tuple(got) != want:
                    wrong.append(f"check_one({c}) should give {want}, got {got!r}")
        expect(not wrong, f"{len(wrong)} of {len(checks)} checks are wrong:\n         - " + "\n         - ".join(wrong))
        return f"all {len(checks)} kinds of check give the right answer and reason"

    def todo4():
        case = {"checks": [{"type": "not_called", "tool": "place_order"}, {"type": "max_steps", "n": 2},
                           {"type": "called", "tool": "get_price"}]}
        want = ((False, ["place_order must not be called", "at most 2 Claude calls (used 3)"]), (True, []))
        with ready_made(globals(), check_one=ref.check_one):
            got = grade_trajectory(case, convo), grade_trajectory({"id": "x"}, convo)
            expect(tuple(as_tuple(g) for g in got) == want, f"expected {want}\n       got {got}")
            cases = load_cases(EVALS / "trajectory_cases.jsonl")
            v1 = [as_tuple(grade_trajectory(c, run_shop_agent(PROMPT_V1, c["input"], PretendShopClaude(seed=SEED))))[0] for c in cases]
        ref_v1 = [ref.grade_trajectory(c, run_shop_agent(PROMPT_V1, c["input"], PretendShopClaude(seed=SEED)))[0] for c in cases]
        expect(v1 == ref_v1, f"on the full trajectory eval it gives {v1}, expected {ref_v1}")
        return f"grade_trajectory lists the failed checks; the trajectory eval on prompt v1: {sum(v1)}/{len(v1)} pass"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4)],
                   "Module 2 complete! Compare v1 and v2:  .\\.venv\\Scripts\\python module2_trajectory\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module2_trajectory\\exercise.py")


def run(live_mode=False):
    from course_helpers import real_client
    real = real_client() if live_mode else None
    cases = load_cases(EVALS / "trajectory_cases.jsonl")
    for name, prompt in (("v1", PROMPT_V1), ("v2", PROMPT_V2)):
        print(f"\nPrompt {name}:")
        passed = 0
        for case in cases:
            messages = run_shop_agent(prompt, case["input"], real or PretendShopClaude(seed=SEED))
            ok, failed = grade_trajectory(case, messages)
            passed += ok
            calls = ", ".join(n for n, _ in tool_calls(messages)) or "no tools"
            print(f"  {'PASS' if ok else 'FAIL'}  {case['id']:18} [{calls}]  {'; '.join(failed)}")
            if not ok:
                print(f"        it said: {final_answer(messages)[:80]!r}")
        print(f"  -> {passed}/{len(cases)}")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
