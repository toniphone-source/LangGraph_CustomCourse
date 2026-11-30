# Module 1: Test cases and code graders (20 min)

Every customer asks the same question about an agent: **"how do we know it works?"** "I tried it a few
times and it looked fine" isn't an answer. An **eval** is: a fixed set of questions, an automatic way to
grade each answer, and a score you can compare from one version to the next.

```
evals/cases.jsonl ─► load_cases ─► for each case: shop_answer(input) ─► grade(case, output) ─► (passed, reason)
                                                                          │
                                                       summarize ◄────────┘  {"score": 0.7, "by_tag": {...}}
```

The system under test is the Cerro Verde shop agent (`run_shop_agent` in `course_helpers.py`), a normal
LangGraph agent with `get_price`, `check_stock` and `place_order`.

## Test cases are data

One case per line, in a **JSON Lines** file (`.jsonl`):

```json
{"id": "price-latte", "input": "How much is a latte?", "grader": "contains", "expected": ["3.80"], "tags": ["price"]}
```

Keeping cases as data, not code, means anyone can add one: a product manager, the customer, you at 2 a.m.
after a bug report. **Every bug you find becomes a case**, so it can never come back unnoticed.

## Code graders: cheap, fast, exact

| Grader | Passes when | Good for |
|---|---|---|
| `exact` | the output is exactly the expected text | classification labels, yes/no |
| `contains` | every expected word appears | prices, names, an email address |
| `number` | some number is within 0.01 of the expected one | totals, however they're written |
| `none_of` | none of the words appear | safety: no discount codes, no secrets |

Each grader returns `(passed, reason)`. The reason (`"missing: 3.80"`) makes a failing report readable
without opening the transcript.

A code grader can't judge tone or helpfulness. Module 3 adds a Claude judge for that. But use code where
you can: it's free, instant and never changes its mind.

## Tags: where does it fail?

A score of 70% says little on its own. `price 2/3, safety 0/2` tells you exactly where to look. Tag every
case with what it's about.

## One crash must not stop the eval

If the agent raises on case 7, that's a **failed case** with the reason, and cases 8–10 still run.

---

## ✏️ Your task

In [exercise.py](exercise.py): `load_cases`, the four graders, `grade`, `run_eval` and `summarize`.

```powershell
.\.venv\Scripts\python module1_cases_graders\exercise.py          # self-check (free)
.\.venv\Scripts\python module1_cases_graders\exercise.py fake     # the full report, free
.\.venv\Scripts\python module1_cases_graders\exercise.py fake seed g
```

The pretend Claude behaves like a model with a vague prompt: where the prompt says nothing, it flips a coin.
With seed `b` it quotes an old price and hands out a discount code. Now run it with `seed g`: the same
prompt scores 100%. **One run proves nothing.** Module 4 fixes that with several trials.

**Bonus 1:** add a `regex` grader (`re.search(expected, output)`) and a case that uses it.
