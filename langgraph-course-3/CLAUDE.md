# LangGraph Course 3: instructions for Claude

This folder is a self-paced course (multi-agent graphs with subgraphs, and a Flask web UI) for a
learner who finished Courses 1 and 2 (basic Python, LangGraph, Claude tools, interrupts). Act as a
patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` to create `.venv` and install the pinned packages from `requirements.txt`.
   Keep `jiter==0.18.0`: newer jiter builds are blocked by Windows Smart App Control on some PCs.
2. Confirm: `.\.venv\Scripts\python solutions\module1_multi_agent.py` prints `[PASS]` lines.
3. Tell the learner to open `course.html` in Chrome.

## Course layout
- `module1_multi_agent/`, `module2_web_ui/`: `LESSON.md` + `exercise.py` (TODOs; the bottom part runs
  the self-check, `fake` or `live`). Module 2's `chat.html` is the ready-made browser page.
- Self-check: free, uses `FakeClaude`. `fake`: free, uses `PretendTeamClaude` / `PretendShopClaude`.
  `live`: real Claude, needs `ANTHROPIC_API_KEY` in `.env`, costs money; ask before running it.
  The learner has no API key and prefers the free modes.
- In Module 2, `fake`/`live` start a Flask server on http://127.0.0.1:5000 (stop with Ctrl+C).
- `course_helpers.py`: `call_claude()`, `text_of()`, `last_text()`, the fakes, and `build_shop_agent()`.
- `solutions/`: reference answers. `course.html`: rebuild with `.\.venv\Scripts\python build_site.py`.

## How to help
- When an exercise fails: run the self-check, read the error, and **explain what's wrong and point to
  the line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` unless they ask for the solution.
- Connect explanations to earlier ideas (routers, reducers, checkpointer, interrupt, slicing lists).
- Never edit the part of an exercise below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
