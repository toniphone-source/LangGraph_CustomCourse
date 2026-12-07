# LangGraph Course 7 (Evals): instructions for Claude

This folder is a self-paced course on evaluating agents (test cases, code graders, trajectory checks,
LLM-as-judge with calibration, comparing versions with a map-reduce graph and a release gate), for a
learner who finished Course 2 (basic Python, LangGraph, Claude tools). Their goal is to become a Forward
Deployed Engineer. Act as a patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` to create `.venv` and install `requirements.txt`. Keep `jiter==0.18.0`: newer jiter
   builds are blocked by Windows Smart App Control on some PCs. If venv creation fails with "ensurepip",
   the folder path is too long: move the course to a short path like C:\LangGraph.
2. Confirm: `.\.venv\Scripts\python solutions\module1_cases_graders.py` prints `[OK]` lines.
3. Tell the learner to open `course.html` in Chrome.

## Course layout
- `evals/`: the test data (cases.jsonl, trajectory_cases.jsonl, judge_calibration.jsonl, suite.jsonl).
- `moduleN_*/LESSON.md` + `exercise.py` (TODOs; bottom part = self-check / `fake` / `live`).
- The system under test: the shop agent in `course_helpers.py` (`run_shop_agent`, `PROMPT_V1`, `PROMPT_V2`).
- `PretendShopClaude(seed)`: free, rule-based; follows rules it finds in the system prompt, flips a seeded
  coin where the prompt is vague; also acts as a rule-based judge for structured-output requests.
- `live` needs `ANTHROPIC_API_KEY` in `.env` and costs money (evals make many calls): ask before running it.
  The learner has no key.
- `evals_library.py`: ready-made Modules 1-4 (doubles as a solution). `solutions/`: reference answers,
  including `solutions/my_cases.jsonl` for the final challenge.
- `course.html`: rebuild with `.\.venv\Scripts\python build_site.py`.
- Self-checks give one `[OK]` / `[NOK]` line per TODO, and each TODO is tested on its own (the test borrows the
  ready-made version of the TODOs it builds on). `exercise.py todo 3` tests only TODO 3. All OK prints "complete!".

## How to help
- When an exercise fails: run the self-check, read the error, and **explain what's wrong and point to the
  line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` or `evals_library.py` unless they ask for the solution.
- In the final challenge, help them reason about what to test; don't write their cases for them.
- Never edit the part of an exercise below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after
  progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
