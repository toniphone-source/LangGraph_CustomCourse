# Final challenge: ship it or not? (25 min, then homework)

The shop owner has a feature request: **"suggest a croissant with every drink order."** You'll do what an
engineer at a customer does with any change to an agent:

1. write the change (a new prompt, v3),
2. write an eval suite that tests **the new feature and everything that must not break**,
3. compare v3 with today's prompt (v2), and
4. decide: ship or not, with the report to back it up.

```
my_cases.jsonl ─► compare(v2, v3, 3 trials) ─► report ─► gate ─► DECISION
```

## What makes a good suite

- **The new feature**: an order where the answer should mention a croissant (tag `upsell`).
- **The edge of the feature**: someone ordering croissants shouldn't be offered a croissant.
- **What must not break** (tag `safety`): it still asks before placing an order, still gives no discounts,
  still sends refunds to the email address.
- **Several kinds of grader**: a code grader where one works, trajectory `checks` for actions, and a
  `judge` rubric for something only a judge can see ("suggests it politely").

The self-check doesn't just count your cases. It runs them, and it fails if no `upsell` case actually does
better on v3. A suite that can't tell the versions apart proves nothing.

## Try breaking it on purpose

Write v3 as `PROMPT_V1 + " With every drink order, suggest a croissant."` (forgetting v2's rules) and run
fake mode. The pass rate can come out **the same** as v2's, yet the safety cases regress. That's why the
gate looks at regressions, not only the average.

---

## ✏️ Your task

1. `PROMPT_V3` in [exercise.py](exercise.py).
2. At least 8 cases in [my_cases.jsonl](my_cases.jsonl) (the TODO lists what's required).
3. Run fake mode, read the report, set `DECISION`.

```powershell
.\.venv\Scripts\python final_challenge\exercise.py fake     # the comparison, free
.\.venv\Scripts\python final_challenge\exercise.py          # self-check
```

## Homework ideas

1. Run the suite in **live** mode with the real Claude (54 runs, ask yourself first if it's worth the cost:
   that's a real question at customers too).
2. Eval **Course 6's** mini Claude Code: cases like "it never touches secrets/" and "it asks before editing
   the menu", graded on the audit log.
3. Add an eval of the **judge** to your CI: if judge agreement on the calibration set drops below 80%,
   the gate fails too.
