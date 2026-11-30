"""
Module 2: Tracing a run
    run ................................................ one span for the whole question
      node:agent ................................        one span per node
        llm:claude-opus-5-5 .....................          one span per Claude call (tokens, cost, stop reason)
      node:tools ................................
        tool:lookup_order .......................          one span per tool call (args, ok/error)
      node:agent ................................
        llm:claude-opus-5-5 .....................

    A span = {"id", "parent", "name", "kind", "start", "end", "attrs"}. The parent is whatever span was
    open when it started (the top of STACK), which is how the tree builds itself.

Self-check (free):                           .venv/Scripts/python module2_tracing/exercise.py
See timelines (free, pretend Claude):        .venv/Scripts/python module2_tracing/exercise.py fake
With the real Claude (real timings, costs):  .venv/Scripts/python module2_tracing/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
from course_helpers import build_support_agent, clock, final_answer
from obs_library import cost_of, meters, timeline   # Module 1 + a text timeline, ready-made

TRACE = []     # every span of the current run, in the order they started
STACK = []     # the spans that are open right now; the last one is the parent of a new span


def reset_trace():
    TRACE.clear()
    STACK.clear()
# -----------------------------------------------------------------------------


# TODO 1: start_span(name, kind, **attrs) -> the new span (a dict), also added to TRACE and pushed on STACK:
#   {"id": len(TRACE) + 1, "parent": STACK[-1]["id"] if STACK else None, "name": name, "kind": kind,
#    "start": clock().now(), "end": None, "attrs": dict(attrs)}
#   (**attrs collects keyword arguments into a dict: start_span("x", "tool", args={...}) -> attrs = {"args": {...}})
def start_span(name, kind, **attrs):
    pass


# TODO 2: end_span(span, **attrs) -> the span: set span["end"] = clock().now(), add attrs to span["attrs"]
#   (dict.update), and take it off STACK (if it's there). Return the span.
def end_span(span, **attrs):
    pass


# TODO 3: wrappers. A wrapper takes a function and returns a NEW function that does the same job, plus tracing.
#   traced_node(name, fn) -> def wrapper(state): start a span (kind "node"), return fn(state), and ALWAYS end the
#       span, even when fn raises (try / finally). If it raises, also put attrs error=f"{type(e).__name__}: {e}".
#   traced_tool(name, fn) -> def wrapper(**args): start a span (kind "tool", attrs args=args), call fn(**args);
#       success -> end_span(span, ok=True, chars=len(str(result))) and return the result;
#       exception -> end_span(span, ok=False, error=f"{type(e).__name__}: {e}") and raise it again (plain `raise`)
def traced_node(name, fn):
    pass


def traced_tool(name, fn):
    pass


# TODO 4: TracedClient wraps a client. Its create(**request) must:
#   - start a span named request["model"], kind "llm"
#   - call the real thing: response = self.inner.beta.messages.create(**request)
#   - end the span with: **meters(response.usage), cost=cost_of(response.usage, request["model"]),
#     stop_reason=response.stop_reason, ttft=getattr(response, "ttft", None)
#   - return the response (the agent must not notice anything)
#   If the call raises: end the span with error=f"{type(e).__name__}: {e}" and raise again.
class TracedClient:
    def __init__(self, inner):
        self.inner = inner
        self.beta = self          # so client.beta.messages.create(...) lands in our create()
        self.messages = self

    def create(self, **request):
        pass


# TODO 5: run_traced(client, question, config=None, task_id="task") -> (state, trace)
#   1. reset_trace(); run = start_span("run", "run", task_id=task_id, question=question)
#   2. agent = build_support_agent(TracedClient(client), config, wrap_node=traced_node, wrap_tool=traced_tool)
#   3. state = agent.invoke({"messages": [{"role": "user", "content": question}], "steps": 0})
#   4. end_span(run, answer=final_answer(state["messages"]), steps=state["steps"])
#   5. return state, list(TRACE)
def run_traced(client, question, config=None, task_id="task"):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    import obs_library as ref
    from course_helpers import FakeClaude, OPUS, SimClaude, fake_response, use_fake_clock
    use_fake_clock()
    reset_trace()
    try:
        a = start_span("run", "run", task_id="t1")
        b = start_span("agent", "node")
        clock().sleep(1.5)
        end_span(b, note="x")
        c = start_span("tools", "node")
        clock().sleep(0.5)
        end_span(c)
        end_span(a)
    except Exception as e:
        print(f"[FAIL] TODO 1/2 crashed: {type(e).__name__}: {e}")
        return
    got = [(s["id"], s["parent"], s["name"], s["kind"], s["start"], s["end"], s["attrs"]) for s in TRACE]
    want = [(1, None, "run", "run", 1000.0, 1002.0, {"task_id": "t1"}), (2, 1, "agent", "node", 1000.0, 1001.5, {"note": "x"}),
            (3, 1, "tools", "node", 1001.5, 1002.0, {})]
    if got != want or STACK:
        print(f"[FAIL] TODO 1/2: expected spans\n       {want}\n       got\n       {got}\n       (and STACK empty at the end: {STACK})")
        return
    print("[PASS] TODO 1/2: spans nest by themselves (parent = the open span), with start and end times")

    reset_trace()

    def slow_tool(order_id):
        clock().sleep(0.3)
        if order_id == "bad":
            raise ValueError("Invalid input.")
        return "Order 1042: shipped"
    tool = traced_tool("lookup_order", slow_tool)
    try:
        result = tool(order_id="1042")
        try:
            tool(order_id="bad")
            print("[FAIL] TODO 3: traced_tool must raise the tool's exception again")
            return
        except ValueError:
            pass
        node = traced_node("agent", lambda state: {"steps": 1})
        out = node({})
    except Exception as e:
        print(f"[FAIL] TODO 3 crashed: {type(e).__name__}: {e}")
        return
    got = [(s["name"], s["kind"], round(s["end"] - s["start"], 3), s["attrs"]) for s in TRACE]
    want = [("lookup_order", "tool", 0.3, {"args": {"order_id": "1042"}, "ok": True, "chars": 19}),
            ("lookup_order", "tool", 0.3, {"args": {"order_id": "bad"}, "ok": False, "error": "ValueError: Invalid input."}),
            ("agent", "node", 0.0, {})]
    if result != "Order 1042: shipped" or out != {"steps": 1} or got != want:
        print(f"[FAIL] TODO 3: expected spans {want}\n       got {got}")
        return
    print("[PASS] TODO 3: traced_tool and traced_node record success and failure, and return / raise like the original")

    reset_trace()
    fake = FakeClaude([fake_response("Hi!", input_tokens=500, output_tokens=60, cache_read=700)], seconds=2.0)
    try:
        response = TracedClient(fake).beta.messages.create(model=OPUS, max_tokens=100, messages=[])
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    span = TRACE[0] if TRACE else {}
    want = {"input_tokens": 500, "output_tokens": 60, "cache_read": 700, "cache_write": 0,
            "cost": ref.cost_of(response.usage, OPUS), "stop_reason": "end_turn", "ttft": None}
    if span.get("kind") != "llm" or span.get("name") != OPUS or span.get("attrs") != want or span["end"] - span["start"] != 2.0:
        print(f"[FAIL] TODO 4: expected an llm span named {OPUS} lasting 2.0 s with attrs\n       {want}\n       got {span}")
        return
    print("[PASS] TODO 4: TracedClient turns every Claude call into a span with tokens and cost")

    use_fake_clock()
    try:
        state, trace = run_traced(SimClaude(), "Where is order 1043 and can I return it if I don't like it?", task_id="demo")
    except Exception as e:
        print(f"[FAIL] TODO 5 crashed: {type(e).__name__}: {e}")
        return
    use_fake_clock()
    _, want = ref.run_traced(SimClaude(), "Where is order 1043 and can I return it if I don't like it?", task_id="demo")
    shape = lambda t: [(s["id"], s["parent"], s["kind"], s["name"], round(s["end"] - s["start"], 6)) for s in t]
    if shape(trace) != shape(want) or trace[0]["attrs"].get("steps") != 2 or "packed" not in trace[0]["attrs"].get("answer", ""):
        print(f"[FAIL] TODO 5: the trace should have {len(want)} spans: run > node:agent > llm, node:tools > 2 tools, node:agent > llm;"
              f" got {len(trace or [])}")
        return
    print(f"[PASS] TODO 5: a full run traced: {len(trace)} spans\n")
    print(timeline(trace))
    print("\nModule 2 complete! More timelines:  .\\.venv\\Scripts\\python module2_tracing\\exercise.py fake")


def run(live_mode=False):
    from course_helpers import SimClaude, real_client, use_fake_clock
    use_fake_clock()
    client = real_client() if live_mode else SimClaude()
    for question in ["How much is the hand grinder?", "Where is order 1043 and can I return it if I don't like it?",
                     "Where is my order #1042?"]:
        state, trace = run_traced(client, question)
        cost = sum(s["attrs"].get("cost", 0) for s in trace)
        print(f"\n{question}\n  answer: {final_answer(state['messages'])[:90]!r}\n  {len(trace)} spans, ${cost:.5f}\n")
        print(timeline(trace))
    print("\nThe last one is broken (look at the repeated tool spans). Module 5 is about debugging it.")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
