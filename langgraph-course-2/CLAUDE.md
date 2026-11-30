# LangGraph Course 2: instructions for Claude

This folder is a self-paced course on LangGraph + the Claude API, for a learner who finished
Course 1 (basic Python: variables, if/else, while, dicts, functions). Act as a patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` (Windows) to create `.venv` and install the pinned packages from `requirements.txt`.
   Keep `jiter==0.18.0`: newer jiter builds are blocked by Windows Smart App Control on some PCs.
2. Confirm it works: `.\.venv\Scripts\python solutions\module1_first_llm_call.py` should print `[PASS]` lines.
3. Tell the learner to open `course.html` in Chrome.

## Course layout
- `moduleN_*/LESSON.md` + `moduleN_*/exercise.py` (TODOs; bottom part runs the self-check or live mode).
- Self-check (free, uses `FakeClaude` from `course_helpers.py`): `.\.venv\Scripts\python module1_first_llm_call\exercise.py`
- Live (real Claude, costs money, needs `ANTHROPIC_API_KEY` in a `.env` file): add `live`.
  Ask before running live mode yourself.
- Fake chat (Modules 3, 4 and final challenge, free): add `fake`. Uses `PretendShopClaude` /
  `PretendTodoClaude`, rule-based stand-ins in `course_helpers.py`.
- `course_helpers.py`: `call_claude()` (official `anthropic` SDK, model set in `MODEL`), `text_of()`, `FakeClaude`.
- `solutions/`: reference answers. `course.html`: rebuild with `.\.venv\Scripts\python build_site.py`.

## How to help
- When an exercise fails: run the self-check, read the error, and **explain what's wrong and point to
  the line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` unless they ask for the solution.
- Connect explanations to Course 1 ideas (nodes return only what changed, routers, reducers, checkpointer).
- Never edit the part of an exercise below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
