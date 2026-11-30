"""
SOLUTION: Module 5, debugging an execution
    "Where is my order #1042?"  ->  6 Claude calls, 5 failed tool calls, no answer. What happened?

    1. the trace:      find_loops()   -> the same call, again and again
                       first_error()  -> where it went wrong first, and the error text
    2. the history:    get_state_history() -> every checkpoint the graph saved: step, next node, messages
    3. the fix:        lookup_order_fixed() accepts "#1042"
    4. the replay:     go back to the checkpoint just before the first tool call and run on from THERE
                       (the earlier Claude call isn't paid for again)

Self-check (free):                             .venv/Scripts/python module5_debugging/exercise.py
The whole investigation (free, pretend):       .venv/Scripts/python module5_debugging/exercise.py fake
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import json
import re
from langgraph.checkpoint.memory import InMemorySaver
from course_helpers import ORDER_SPEC, ORDERS, TOOLSETS, build_support_agent, lookup_order
from obs_library import run_traced, timeline   # Module 2, ready-made

BROKEN_QUESTION = "Where is my order #1042?"


def describe(message):
    """One short line for a message (done for you)."""
    if isinstance(message["content"], str):
        return f"{message['role']}: {message['content'][:40]}"
    parts = []
    for b in message["content"]:
        if b["type"] == "tool_use":
            parts.append(f"tool_use {b['name']}({json.dumps(b['input'])})")
        elif b["type"] == "tool_result":
            parts.append(("ERROR " if b.get("is_error") else "") + f"result {str(b['content'])[:30]!r}")
        elif b["type"] == "text":
            parts.append(f"text {b['text'][:30]!r}")
    return f"{message['role']}: " + ", ".join(parts)
# -----------------------------------------------------------------------------


def find_loops(trace, min_repeats=3):
    counts, first_args = {}, {}
    for s in trace:
        if s["kind"] != "tool":
            continue
        key = (s["name"], json.dumps(s["attrs"].get("args", {}), sort_keys=True))
        counts[key] = counts.get(key, 0) + 1
        first_args.setdefault(key, s["attrs"].get("args", {}))
    return [(name, first_args[(name, args)], n) for (name, args), n in counts.items() if n >= min_repeats]


def first_error(trace):
    start = trace[0]["start"]
    for s in sorted(trace, key=lambda s: s["start"]):
        if s["attrs"].get("ok") is False or s["attrs"].get("error"):
            return {"span": f"{s['kind']}:{s['name']}", "error": s["attrs"].get("error"), "at": s["start"] - start}
    return None


def story(history):
    lines = []
    for snap in reversed(history):
        messages = snap.values.get("messages", [])
        last = describe(messages[-1]) if messages else "(no messages)"
        lines.append(f"step {snap.metadata['step']}: next {list(snap.next) or ['END']} | {last}")
    return lines


def lookup_order_fixed(order_id):
    clean = re.sub(r"\D", "", str(order_id))
    if clean not in ORDERS:
        raise ValueError(f"No order {clean!r}. Order ids are digits only, like 1042.")
    return lookup_order(clean)


def replay_from_first_tools(agent, config):
    history = list(agent.get_state_history(config))
    snapshot = [s for s in history if s.next == ("tools",)][-1]
    return agent.invoke(None, snapshot.config)


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def investigate(verbose):
    from course_helpers import SimClaude, final_answer, use_fake_clock
    import obs_library as ref
    use_fake_clock()
    client = SimClaude()
    tools = dict(TOOLSETS["lean"])          # our own copy, so the fix doesn't leak into other modules
    saver = InMemorySaver()
    state, trace = run_traced(client, BROKEN_QUESTION, {"toolset": tools}, task_id="broken", checkpointer=saver, thread="broken")
    agent = build_support_agent(client, {"toolset": tools}, checkpointer=saver)
    config = {"configurable": {"thread_id": "broken"}}
    return client, tools, state, trace, agent, config, ref


def check():
    client, tools, state, trace, agent, config, ref = investigate(False)
    try:
        loops = find_loops(trace)
    except Exception as e:
        print(f"[FAIL] TODO 1 crashed: {type(e).__name__}: {e}")
        return
    if loops != [("lookup_order", {"order_id": "#1042"}, 5)]:
        print(f"[FAIL] TODO 1: expected [('lookup_order', {{'order_id': '#1042'}}, 5)], got {loops}")
        return
    print(f"[PASS] TODO 1: loop found: lookup_order({{'order_id': '#1042'}}) x5")

    try:
        err = first_error(trace)
        clean = first_error([dict(s, attrs={k: v for k, v in s["attrs"].items() if k not in ("ok", "error")}) for s in trace])
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    want_at = next(s["start"] for s in trace if s["kind"] == "tool") - trace[0]["start"]
    if not err or err.get("span") != "tool:lookup_order" or err.get("error") != "ValueError: Invalid input." \
            or abs(err.get("at", -1) - want_at) > 1e-9 or clean is not None:
        print(f"[FAIL] TODO 2: expected {{'span': 'tool:lookup_order', 'error': 'ValueError: Invalid input.', 'at': {want_at:.2f}}}"
              f" (and None for a trace without errors), got {err} / {clean}")
        return
    print(f"[PASS] TODO 2: first error at {err['at']:.2f}s in {err['span']}: {err['error']}")

    history = list(agent.get_state_history(config))
    try:
        lines = story(history)
    except Exception as e:
        print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
        return
    want0 = ["step -1: next ['__start__'] | (no messages)", "step 0: next ['agent'] | user: Where is my order #1042?",
             "step 1: next ['tools'] | assistant: tool_use lookup_order({\"order_id\": \"#1042\"})"]
    if not lines or lines[:3] != want0 or len(lines) != len(history) or not lines[-1].startswith("step ") or "['END']" not in lines[-1]:
        print(f"[FAIL] TODO 3: the story should start with\n         " + "\n         ".join(want0) +
              f"\n       and end with next ['END']; got\n         " + "\n         ".join((lines or [])[:3]))
        return
    print(f"[PASS] TODO 3: the story has {len(lines)} checkpoints; the last: {lines[-1][:70]}")

    tests = [("#1042", True), ("1042 ", True), ("# 1043", True), ("9999", False)]
    for value, ok in tests:
        try:
            got = lookup_order_fixed(value)
            if not ok:
                print(f"[FAIL] TODO 4: lookup_order_fixed({value!r}) should raise ValueError")
                return
        except ValueError as e:
            if ok:
                print(f"[FAIL] TODO 4: lookup_order_fixed({value!r}) raised {e}")
                return
            if "digits" not in str(e):
                print(f"[FAIL] TODO 4: the error should say order ids are digits only, got {e}")
                return
            continue
        if not got.startswith(f"Order {re.sub(r'[^0-9]', '', value)}:"):
            print(f"[FAIL] TODO 4: lookup_order_fixed({value!r}) returned {got!r}")
            return
    print("[PASS] TODO 4: lookup_order_fixed accepts '#1042' and explains bad ids")

    tools["lookup_order"] = (ORDER_SPEC, lookup_order_fixed)
    before = len(client.requests)
    try:
        replay = replay_from_first_tools(agent, config)
    except Exception as e:
        print(f"[FAIL] TODO 5 crashed: {type(e).__name__}: {e}")
        return
    from course_helpers import final_answer
    calls = len(client.requests) - before
    if not replay or "shipped" not in final_answer(replay["messages"]) or calls != 1:
        print(f"[FAIL] TODO 5: the replay should answer 'shipped' with ONE new Claude call; got {calls} calls,"
              f" answer {final_answer(replay['messages'])[:80] if replay else None!r}")
        return
    print(f"[PASS] TODO 5: replayed from the first tool call: fixed with 1 Claude call instead of a fresh run")
    print("\nModule 5 complete! Walk through the whole investigation:  .\\.venv\\Scripts\\python module5_debugging\\exercise.py fake")


def run():
    from course_helpers import final_answer
    client, tools, state, trace, agent, config, ref = investigate(True)
    print(f"Question: {BROKEN_QUESTION}\nAnswer: {final_answer(state['messages'])!r}  (empty: it never answered)\n")
    print(timeline(trace))
    cost = sum(s["attrs"].get("cost", 0) for s in trace)
    print(f"\n1. loops: {find_loops(trace)}\n2. first error: {first_error(trace)}\n3. the story (checkpoints):")
    for line in story(list(agent.get_state_history(config))):
        print(f"     {line}")
    tools["lookup_order"] = (ORDER_SPEC, lookup_order_fixed)
    before = len(client.requests)
    replay = replay_from_first_tools(agent, config)
    print(f"\n4. fixed the tool, replayed from the first tool call: {len(client.requests) - before} Claude call(s)")
    print(f"   answer: {final_answer(replay['messages'])!r}")
    print(f"   the broken run cost ${cost:.5f}; the loop was stopped only by max_steps. Without that limit it would")
    print("   have gone on: a step budget (Course 6) is what turns a bug into a cheap bug.")


if __name__ == "__main__":
    if "fake" in sys.argv[1:] or "live" in sys.argv[1:]:
        run()
    else:
        check()
