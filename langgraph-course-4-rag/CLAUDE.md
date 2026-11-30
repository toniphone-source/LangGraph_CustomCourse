# LangGraph Course 4 (RAG): instructions for Claude

This folder is a self-paced course on Retrieval-Augmented Generation with LangGraph, for a learner who
finished Course 2 (basic Python, LangGraph, Claude tools, memory). Act as a patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` to create `.venv` and install `requirements.txt`. Keep `jiter==0.18.0`: newer jiter
   builds are blocked by Windows Smart App Control on some PCs. If venv creation fails with "ensurepip",
   the folder path is too long: move the course to a short path like C:\LangGraph.
2. Confirm: `.\.venv\Scripts\python solutions\module1_chunking.py` prints `[PASS]` lines.
3. Tell the learner to open `course.html` in Chrome.

## Course layout
- `docs/`: the knowledge base (fictional coffee shop). `final_challenge/my_docs/`: the learner's own notes.
- `moduleN_*/LESSON.md` + `exercise.py` (TODOs; bottom part = self-check / `try` / `fake` / `live`).
  Modules 1-2 are plain Python (`try` mode). Modules 3, 4 and final use Claude: self-check uses `FakeClaude`,
  `fake` uses `PretendRagClaude` (free), `live` needs `ANTHROPIC_API_KEY` in `.env` and costs money:
  ask before running live mode.
- `rag_library.py`: ready-made chunking/search/prompt (it doubles as a solution for Modules 1-3).
- `course_helpers.py`: `call_claude()`, `text_of()`, `last_text()`, the fakes.
- `solutions/`: reference answers. `course.html`: rebuild with `.\.venv\Scripts\python build_site.py`.

## How to help
- When an exercise fails: run the self-check, read the error, and **explain what's wrong and point to the
  line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` or `rag_library.py` unless they ask for the solution.
- Connect explanations to earlier ideas (routers, reducers, checkpointer, tools, list comprehensions).
- Never edit the part of an exercise below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
