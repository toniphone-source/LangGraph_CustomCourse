# LangGraph Course 1: instructions for Claude

This folder is a self-paced beginner course on LangGraph. The person working here is a **learner**
with basic Python (variables, if/else, while). Act as a patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` (Windows) to create `.venv` and install LangGraph. On Mac/Linux:
   `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
2. Confirm it works: run `.\.venv\Scripts\python solutions\module0_warmup.py` (it should print `[PASS]` lines).
3. Tell the learner to open `course.html` in Chrome and start at "Start here".

## Course layout
- `moduleN_*/LESSON.md`: the lesson. `moduleN_*/exercise.py`: the learner's exercise with TODOs
  and a self-check at the bottom (prints `[PASS]`/`[FAIL]`).
- Run an exercise: `.\.venv\Scripts\python module1_first_graph\exercise.py`
  (final challenge: add `test` for the self-check, nothing to chat).
- `solutions/`: reference answers. `course.html`: the course as a web page (rebuild with
  `.\.venv\Scripts\python build_site.py` after editing lessons).

## How to help
- When an exercise fails: run it, read the error, and **explain what's wrong and point to the
  line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` unless they ask for the solution.
- Keep explanations short and connect them to Python they know (if/else, while, dicts, functions).
- Never edit the self-check section below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
