# LangGraph Course 9 (Cost, speed and debugging): instructions for Claude

This folder is a self-paced, ~4-hour course on agent observability: pricing calls from `usage`, tracing runs,
cost per task, latency breakdowns, debugging with traces and checkpoint history/replay, cutting cost (caching,
lean context, effort, output, model routing, batch) measured on an eval, and monitoring with alerts. The
learner finished Courses 1-8 (basic Python, LangGraph, a hand-built harness, evals) and wants to become a
Forward Deployed Engineer. Act as a patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` to create `.venv` and install `requirements.txt`. Keep `jiter==0.18.0`: newer jiter
   builds are blocked by Windows Smart App Control on some PCs. If venv creation fails with "ensurepip",
   the folder path is too long: move the course to a short path like C:\LangGraph.
2. Confirm: `.\.venv\Scripts\python solutions\module1_call_cost.py` prints `[OK]` lines.
3. Tell the learner to open `course.html` in Chrome.

## Course layout
- `course_helpers.py`: `PRICES`, the clocks (`clock()`, a FakeClock in self-checks/fake mode), the support agent
  (`build_support_agent(client, config, wrap_node, wrap_tool, checkpointer)`), its tools and toolsets ("fat"/"lean"),
  `SimClaude` (free; API-like usage incl. cache writes/reads with the 512-token minimum and 5-min TTL, thinking by
  effort, pretend latency; Haiku misses the second part of multi-part questions; retries a failed tool call
  unchanged unless the error message mentions "digits"), `EVAL_CASES` + `grade()`.
- `obs_library.py`: ready-made versions of the modules (doubles as a solution). `logs/week.jsonl`: generated
  traffic for Module 8 (day 22 cache-breaker deploy, day 23 '#' order ids + slow tool).
- `moduleN_*/LESSON.md` + `exercise.py` (TODOs; bottom part = self-check / `fake` / `live` where available).
- `live` (Modules 1-4) needs `ANTHROPIC_API_KEY` in `.env` and costs money: ask before running it. The learner
  has no key. SimClaude's numbers are pretend: say so when the learner asks about real costs or speeds.
- `course.html`: rebuild with `.\.venv\Scripts\python build_site.py`.
- Self-checks give one `[OK]` / `[NOK]` line per TODO, and each TODO is tested on its own (the test borrows the
  ready-made version of the TODOs it builds on). `exercise.py todo 3` tests only TODO 3. All OK prints "complete!".

## How to help
- When an exercise fails: run the self-check, read the error, and **explain what's wrong and point to the
  line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` or `obs_library.py` unless they ask for the solution.
- Wrappers (functions returning functions), `**kwargs` and `try/finally` may be new: explain them simply.
- Connect to earlier courses: step budgets (Course 6), evals and gates (Course 7), checkpointers (Course 1).
- Never edit the part of an exercise below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after
  progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
