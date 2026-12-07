"""
Module 1: What one call costs
    response.usage --meters()--> {"input_tokens": 474, "output_tokens": 162, "cache_read": 0, "cache_write": 0}
                                       |
                                       v  x PRICES[model] (dollars per million tokens)
                    cost_of() --> $0.004136        call_record() --> one row per Claude call
                                       |
                    most_expensive() and cost_by_meter() --> where the money goes

Self-check (free):                         .venv/Scripts/python module1_call_cost/exercise.py
Price some calls (free, pretend Claude):   .venv/Scripts/python module1_call_cost/exercise.py fake
With the real Claude (costs a little):     .venv/Scripts/python module1_call_cost/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
from course_helpers import BATCH_DISCOUNT, HAIKU, OPUS, PRICES, SONNET, usage
# -----------------------------------------------------------------------------


# TODO 1: meters(usage) -> the four token meters of a response, as a dict:
#   {"input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens,
#    "cache_read": usage.cache_read_input_tokens, "cache_write": usage.cache_creation_input_tokens}
#   Some responses don't have the cache fields, or have None in them: count those as 0.
#   HINT: getattr(usage, "cache_read_input_tokens", 0) or 0
def meters(usage):
    pass


# TODO 2: cost_of(usage, model, batch=False, cache_ttl="5m") -> dollars
#   p = PRICES[model] (dollars per MILLION tokens). With m = meters(usage):
#     input_tokens * p["input"] + output_tokens * p["output"]
#     + cache_write * (p["cache_write_1h"] if cache_ttl == "1h" else p["cache_write_5m"])
#     + cache_read * p["cache_read"]
#   ...all divided by 1_000_000. batch=True (the Message Batches API) -> multiply by BATCH_DISCOUNT (half price).
#   EXAMPLE
#     cost_of(usage(input_tokens=1000, output_tokens=200), OPUS)        -> 0.008   (0.004 + 0.004)
#     cost_of(usage(cache_read=10000), OPUS)                             -> 0.002
def cost_of(usage, model, batch=False, cache_ttl="5m"):
    pass


# TODO 3: call_record(response, model) -> one row for the log:
#   {"model": model, <the four meters>, "cost": cost_of(response.usage, model)}
#   HINT: {"model": model, **meters(response.usage), "cost": ...}   (** unpacks a dict into another one)
def call_record(response, model):
    pass


# TODO 4: most_expensive(records, n=3) -> the n records with the highest "cost", most expensive first
#   HINT: sorted(records, key=lambda r: r["cost"], reverse=True)[:n]
def most_expensive(records, n=3):
    pass


# TODO 5: cost_by_meter(records) -> how many dollars each meter cost, over all records:
#   {"input": $, "output": $, "cache_write": $, "cache_read": $}
#   Use each record's own model prices (records can mix models) and the 5-minute cache-write price.
#   EXAMPLE
#     a call with 1000 input and 200 output tokens on OPUS -> {"input": 0.004, "output": 0.004, "cache_write": 0.0, "cache_read": 0.0}
def cost_by_meter(records):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def close(a, b):
    return isinstance(a, (int, float)) and abs(a - b) < 1e-12


def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    from types import SimpleNamespace
    import obs_library as ref
    from course_helpers import crash_line, expect, ready_made, run_todo_tests

    def todo1():
        tests = [usage(input_tokens=474, output_tokens=162, cache_read=0, cache_write=687),
                 SimpleNamespace(input_tokens=10, output_tokens=5, cache_read_input_tokens=None, cache_creation_input_tokens=None),
                 SimpleNamespace(input_tokens=10, output_tokens=5)]
        for u in tests:
            got = meters(u)
            expect(got == ref.meters(u), f"for {vars(u)} expected {ref.meters(u)}, got {got}")
        return "meters (missing or None cache fields count as 0)"

    def todo2():
        cases = [((usage(input_tokens=1000, output_tokens=200), OPUS), 0.008),
                 ((usage(cache_read=10000), OPUS), 0.002),
                 ((usage(cache_write=1_000_000), SONNET), 2.5),
                 ((usage(cache_write=1_000_000), SONNET, False, "1h"), 4.0),
                 ((usage(input_tokens=1_000_000, output_tokens=1_000_000), HAIKU, True), 0.3)]
        wrong = []
        with ready_made(globals(), meters=ref.meters):
            for args, want in cases:
                label = (f"{vars(args[0])} on {args[1]}{' (batch)' if len(args) > 2 and args[2] else ''}"
                         f"{' (1h cache)' if len(args) > 3 else ''}")
                try:
                    got = cost_of(*args)
                except Exception as e:
                    wrong.append(f"{label} crashed: {type(e).__name__}: {e}{crash_line(e)}")
                    continue
                if not close(got, want):
                    wrong.append(f"{label} should cost ${want}, got {got}")
        expect(not wrong, f"{len(wrong)} of {len(cases)} prices are wrong:\n         - " + "\n         - ".join(wrong))
        return "cost_of, including cache writes (5 min and 1 h), cache reads and the batch discount"

    def todo3():
        response = SimpleNamespace(usage=usage(input_tokens=474, output_tokens=162, cache_write=687))
        with ready_made(globals(), meters=ref.meters, cost_of=ref.cost_of):
            got = call_record(response, OPUS)
        want = ref.call_record(response, OPUS)
        expect(got == want, f"expected {want}\n       got {got}")
        return f"call_record -> ${got['cost']:.6f} for that call"

    records = [ref.call_record(SimpleNamespace(usage=usage(input_tokens=i * 100, output_tokens=i * 30)), m)
               for i, m in ((1, OPUS), (5, HAIKU), (3, SONNET), (2, OPUS), (4, OPUS))]

    def todo4():
        got, want = most_expensive(records, 2), ref.most_expensive(records, 2)
        expect(got == want, f"expected the 2 costliest records, most expensive first:\n       {want}\n       got {got}")
        expect(most_expensive(records) == ref.most_expensive(records), "with no n it should return the 3 costliest (n=3 by default)")
        return "most_expensive"

    def todo5():
        rows = records + [ref.call_record(SimpleNamespace(usage=usage(cache_read=5000, cache_write=700)), SONNET)]
        with ready_made(globals(), meters=ref.meters, cost_of=ref.cost_of):
            got = cost_by_meter(rows)
        want = {"input": 0.0, "output": 0.0, "cache_write": 0.0, "cache_read": 0.0}
        for r in rows:
            p = PRICES[r["model"]]
            want["input"] += r["input_tokens"] * p["input"] / 1e6
            want["output"] += r["output_tokens"] * p["output"] / 1e6
            want["cache_write"] += r["cache_write"] * p["cache_write_5m"] / 1e6
            want["cache_read"] += r["cache_read"] * p["cache_read"] / 1e6
        expect(isinstance(got, dict) and set(got) == set(want) and all(close(got[k], want[k]) for k in want),
               f"expected {want}\n       got {got}")
        return "cost_by_meter, with each record's own model prices"

    run_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4), (5, todo5)],
                   "Module 1 complete! Price some real-looking calls:  .\\.venv\\Scripts\\python module1_call_cost\\exercise.py fake",
                   ".\\.venv\\Scripts\\python module1_call_cost\\exercise.py")


def run(live_mode=False):
    from course_helpers import SimClaude, ask, build_support_agent, real_client, use_fake_clock

    class Recorder:
        """A client that writes down every call (Module 2 turns this idea into full tracing)."""
        def __init__(self, inner):
            self.inner, self.records = inner, []
            self.beta = self
            self.messages = self

        def create(self, **request):
            response = self.inner.beta.messages.create(**request)
            self.records.append(call_record(response, request["model"]))
            return response

    use_fake_clock()
    client = Recorder(real_client() if live_mode else SimClaude())
    questions = ["Where is my order 1042?", "How much is the hand grinder?", "How much is the french press, and how much is shipping?"]
    for effort in ("low", "high"):
        agent = build_support_agent(client, {"effort": effort})
        start = len(client.records)
        for q in questions:
            ask(agent, q)
        rows = client.records[start:]
        print(f"\nEffort {effort!r}: {len(rows)} Claude calls for {len(questions)} questions")
        print(f"  {'model':18} {'input':>6} {'output':>6} {'c.read':>6} {'c.write':>7} {'cost':>10}")
        for r in rows:
            print(f"  {r['model']:18} {r['input_tokens']:6} {r['output_tokens']:6} {r['cache_read']:6} {r['cache_write']:7} ${r['cost']:.6f}")
        split = cost_by_meter(rows)
        total = sum(split.values()) or 1
        print("  where the money went: " + ", ".join(f"{k} {v / total:.0%}" for k, v in split.items()))
        print(f"  total ${total:.5f}   (output includes the thinking tokens: raise effort and watch it grow)")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
