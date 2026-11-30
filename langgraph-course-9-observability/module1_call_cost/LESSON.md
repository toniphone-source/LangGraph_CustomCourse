# Module 1: What one call costs (20 min)

Every answer to "what does this agent cost?" starts with one Claude call and its **`usage`** object. If
you can read that, you can price anything.

```
response.usage
  input_tokens                  the part of the prompt that was NOT read from or written to the cache
  output_tokens                 everything Claude wrote, thinking included
  cache_creation_input_tokens   prompt tokens written to the cache on this call
  cache_read_input_tokens       prompt tokens read from the cache on this call
```

**Total prompt size** = `input_tokens` + `cache_creation_input_tokens` + `cache_read_input_tokens`. The
three are priced differently, and that difference is what Module 6 is about.

## The price list

Prices are in **dollars per million tokens** (`PRICES` in `course_helpers.py`):

| Model | Input | Output | Cache write (5 min) | Cache write (1 h) | Cache read |
|---|---|---|---|---|---|
| Claude Opus 5.5 | $4.00 | $20.00 | $5.00 | $8.00 | $0.20 |
| Claude Sonnet 5.5 | $2.00 | $10.00 | $2.50 | $4.00 | $0.10 |
| Claude Haiku 5.5 | $0.10 | $0.50 | $0.125 | $0.20 | $0.01 |

Three things to notice:

- **Output costs 5x input.** And on Opus 5.5, thinking is always on: **thinking tokens are billed as
  output**, even when you don't see them. The `effort` setting is the main control over that (Module 7).
- **A cache write costs a bit more than normal input** (1.25x for the 5-minute cache). **A cache read costs
  very little** (5% of input on Opus 5.5 and Sonnet 5.5). So caching pays as soon as a prefix is read once.
- **The Batch API halves everything** (`BATCH_DISCOUNT`), for work nobody is waiting for.

Prices change. These are the list prices when this course was written; check Anthropic's pricing page
before you quote one to a customer. The numbers that never go out of date are the ones you measure.

## The formula

```python
dollars = (input_tokens  * price["input"]
         + output_tokens * price["output"]
         + cache_write   * price["cache_write_5m"]     # or the 1-hour price
         + cache_read    * price["cache_read"]) / 1_000_000
```

One call of the support agent is a fraction of a cent. That sounds like nothing, until it's 5 calls per
question × 10,000 questions a day. An FDE's job is often to turn "it's cheap" into a real number per task
and per month.

---

## ✏️ Your task

In [exercise.py](exercise.py): `meters`, `cost_of`, `call_record`, `most_expensive` and `cost_by_meter`.

```powershell
.\.venv\Scripts\python module1_call_cost\exercise.py          # self-check (free)
.\.venv\Scripts\python module1_call_cost\exercise.py fake     # price real-looking calls, free
```

Fake mode asks the same three questions at effort `low` and `high` and prints every call with its meters
and price. Look at the "where the money went" line: at high effort, output (mostly thinking) becomes most
of the bill.

**About the numbers in this course:** fake mode uses `SimClaude`, a pretend Claude that bills tokens the way
the API does (meters, cache rules, effort), with pretend sizes and speeds. The *patterns* are real; the exact
numbers are not. Live mode shows you real ones.

**Bonus 1:** add a `monthly_cost(cost_per_task, tasks_per_day)` helper and work out what the support agent
would cost for 10,000 questions a day.
