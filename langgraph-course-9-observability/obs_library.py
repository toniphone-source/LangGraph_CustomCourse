"""
Ready-made versions of the course's modules, so later modules (and the final challenge) can build on them.
Treat it like a solution: don't read it before you've done those modules yourself.
"""
import json
import math

from course_helpers import (BATCH_DISCOUNT, EVAL_CASES, PRICES, SimClaude, build_support_agent, clock, final_answer,
                            grade, tokens_of, use_fake_clock)


# ---------------------------------------------------------------------------
# Module 1: what a call costs
# ---------------------------------------------------------------------------
def meters(usage):
    """The four token meters of a response (missing cache fields count as 0)."""
    return {"input_tokens": getattr(usage, "input_tokens", 0) or 0,
            "output_tokens": getattr(usage, "output_tokens", 0) or 0,
            "cache_read": getattr(usage, "cache_read_input_tokens", 0) or 0,
            "cache_write": getattr(usage, "cache_creation_input_tokens", 0) or 0}


def cost_of(usage, model, batch=False, cache_ttl="5m"):
    p, m = PRICES[model], meters(usage)
    write = p["cache_write_1h"] if cache_ttl == "1h" else p["cache_write_5m"]
    dollars = (m["input_tokens"] * p["input"] + m["output_tokens"] * p["output"]
               + m["cache_write"] * write + m["cache_read"] * p["cache_read"]) / 1_000_000
    return dollars * BATCH_DISCOUNT if batch else dollars


def call_record(response, model):
    return {"model": model, **meters(response.usage), "cost": cost_of(response.usage, model)}


def most_expensive(records, n=3):
    return sorted(records, key=lambda r: r["cost"], reverse=True)[:n]


def cost_by_meter(records):
    out = {"input": 0.0, "output": 0.0, "cache_write": 0.0, "cache_read": 0.0}
    for r in records:
        p = PRICES[r["model"]]
        out["input"] += r["input_tokens"] * p["input"] / 1_000_000
        out["output"] += r["output_tokens"] * p["output"] / 1_000_000
        out["cache_write"] += r["cache_write"] * p["cache_write_5m"] / 1_000_000
        out["cache_read"] += r["cache_read"] * p["cache_read"] / 1_000_000
    return out


# ---------------------------------------------------------------------------
# Module 2: tracing
# ---------------------------------------------------------------------------
TRACE, STACK = [], []


def reset_trace():
    TRACE.clear()
    STACK.clear()


def start_span(name, kind, **attrs):
    span = {"id": len(TRACE) + 1, "parent": STACK[-1]["id"] if STACK else None, "name": name, "kind": kind,
            "start": clock().now(), "end": None, "attrs": dict(attrs)}
    TRACE.append(span)
    STACK.append(span)
    return span


def end_span(span, **attrs):
    span["end"] = clock().now()
    span["attrs"].update(attrs)
    if span in STACK:
        STACK.remove(span)
    return span


def duration(span):
    return (span["end"] if span["end"] is not None else clock().now()) - span["start"]


def traced_node(name, fn):
    def wrapper(state):
        span = start_span(name, "node")
        try:
            return fn(state)
        except Exception as e:
            span["attrs"]["error"] = f"{type(e).__name__}: {e}"
            raise
        finally:
            end_span(span)
    return wrapper


def traced_tool(name, fn):
    def wrapper(**args):
        span = start_span(name, "tool", args=args)
        try:
            result = fn(**args)
        except Exception as e:
            end_span(span, ok=False, error=f"{type(e).__name__}: {e}")
            raise
        end_span(span, ok=True, chars=len(str(result)))
        return result
    return wrapper


class TracedClient:
    """Wraps a client: every messages.create becomes an 'llm' span with tokens, cost and stop reason."""

    def __init__(self, inner):
        self.inner = inner
        self.beta = self
        self.messages = self

    def create(self, **request):
        span = start_span(request["model"], "llm")
        try:
            response = self.inner.beta.messages.create(**request)
        except Exception as e:
            end_span(span, error=f"{type(e).__name__}: {e}")
            raise
        end_span(span, **meters(response.usage), cost=cost_of(response.usage, request["model"]),
                 stop_reason=response.stop_reason, ttft=getattr(response, "ttft", None))
        return response


def run_traced(client, question, config=None, task_id="task", checkpointer=None, thread=None):
    """Run one question through the support agent with tracing on. Returns (final state, the trace)."""
    reset_trace()
    run = start_span("run", "run", task_id=task_id, question=question)
    agent = build_support_agent(TracedClient(client), config, wrap_node=traced_node, wrap_tool=traced_tool,
                                checkpointer=checkpointer)
    graph_config = {"configurable": {"thread_id": thread or task_id}} if checkpointer else None
    try:
        state = agent.invoke({"messages": [{"role": "user", "content": question}], "steps": 0}, graph_config)
    except Exception as e:
        end_span(run, error=f"{type(e).__name__}: {e}")
        raise
    end_span(run, answer=final_answer(state["messages"]), steps=state.get("steps", 0))
    return state, [dict(s, attrs=dict(s["attrs"])) for s in TRACE]


def depth(trace, span):
    by_id, d = {s["id"]: s for s in trace}, 0
    while span["parent"] is not None:
        span, d = by_id[span["parent"]], d + 1
    return d


def timeline(trace, width=40):
    """A text waterfall: one line per span, indented by depth, with a bar where it ran."""
    t0, t1 = trace[0]["start"], max(s["end"] for s in trace)
    total = (t1 - t0) or 1
    lines = []
    for s in trace:
        a = int((s["start"] - t0) / total * width)
        b = max(a + 1, int((s["end"] - t0) / total * width))
        label = ("  " * depth(trace, s) + f"{s['kind']}:{s['name']}")[:30]
        extra = f" ${s['attrs']['cost']:.4f}" if "cost" in s["attrs"] else ""
        extra += " ERROR" if s["attrs"].get("ok") is False or s["attrs"].get("error") else ""
        lines.append(f"{label:30} |{' ' * a}{'#' * (b - a)}{' ' * (width - b)}| {duration(s):6.2f}s{extra}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Module 3: cost per task
# ---------------------------------------------------------------------------
def summarize_run(trace, case=None):
    run = trace[0]
    llm = [s for s in trace if s["kind"] == "llm"]
    tools = [s for s in trace if s["kind"] == "tool"]
    answer = run["attrs"].get("answer", "")
    return {"task_id": run["attrs"].get("task_id"), "type": case.get("type") if case else None,
            "ok": grade(case, answer) if case else None,
            "cost": sum(s["attrs"].get("cost", 0) for s in llm),
            "input_tokens": sum(s["attrs"].get("input_tokens", 0) for s in llm),
            "output_tokens": sum(s["attrs"].get("output_tokens", 0) for s in llm),
            "cache_read": sum(s["attrs"].get("cache_read", 0) for s in llm),
            "cache_write": sum(s["attrs"].get("cache_write", 0) for s in llm),
            "llm_calls": len(llm), "tool_calls": len(tools),
            "errors": sum(1 for s in tools if s["attrs"].get("ok") is False),
            "seconds": duration(run)}


def save_runs(path, rows):
    with open(path, "a", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def load_runs(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def percentile(values, p):
    """Nearest-rank percentile: the smallest value with at least p% of the values at or below it."""
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def group_by(rows, key):
    groups = {}
    for row in rows:
        groups.setdefault(row[key], []).append(row)
    return groups


def cost_per_completed(rows):
    done = sum(1 for r in rows if r["ok"])
    return sum(r["cost"] for r in rows) / done if done else float("inf")


# ---------------------------------------------------------------------------
# Module 4: where the time goes
# ---------------------------------------------------------------------------
def children(trace, span):
    return [s for s in trace if s["parent"] == span["id"]]


def covered_seconds(spans):
    """How much clock time the spans cover together (overlaps counted once)."""
    total, end = 0.0, None
    for s in sorted(spans, key=lambda s: s["start"]):
        if end is None or s["start"] >= end:
            total += s["end"] - s["start"]
            end = s["end"]
        elif s["end"] > end:
            total += s["end"] - end
            end = s["end"]
    return total


def breakdown(trace):
    total = duration(trace[0])
    llm = covered_seconds([s for s in trace if s["kind"] == "llm"])
    tools = covered_seconds([s for s in trace if s["kind"] == "tool"])
    return {"total": total, "llm": llm, "tools": tools, "other": total - llm - tools}


def parallel_saving(trace):
    saving = 0.0
    for node in (s for s in trace if s["kind"] == "node" and s["name"] == "tools"):
        kids = [duration(c) for c in children(trace, node) if c["kind"] == "tool"]
        if len(kids) >= 2:
            saving += sum(kids) - max(kids)
    return saving


# ---------------------------------------------------------------------------
# Modules 6-7: measuring a configuration on the eval
# ---------------------------------------------------------------------------
def cache_stats(rows):
    read = sum(r["cache_read"] for r in rows)
    write = sum(r["cache_write"] for r in rows)
    uncached = sum(r["input_tokens"] for r in rows)
    total = read + write + uncached
    return {"cache_read": read, "cache_write": write, "uncached": uncached, "hit_rate": read / total if total else 0.0}


def run_eval(config, cases=None, client=None):
    """Run every eval case with one configuration (fresh clock and pretend Claude unless a client is given)."""
    if client is None:
        use_fake_clock()
        client = SimClaude()
    rows = []
    for case in cases or EVAL_CASES:
        _, trace = run_traced(client, case["question"], config, task_id=case["id"])
        rows.append(summarize_run(trace, case))
    return rows


def scorecard(rows):
    passed = sum(1 for r in rows if r["ok"])
    return {"pass_rate": passed / len(rows) if rows else 0.0, "cost_per_task": sum(r["cost"] for r in rows) / len(rows),
            "cost_per_completed": cost_per_completed(rows), "p95_seconds": percentile([r["seconds"] for r in rows], 95),
            "output_tokens": sum(r["output_tokens"] for r in rows) / len(rows), "hit_rate": cache_stats(rows)["hit_rate"]}
