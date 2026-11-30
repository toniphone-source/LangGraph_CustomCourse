# LangGraph Course 6 (Agent Harness): instructions for Claude

This folder is a self-paced course on building the harness around an agent (budgets, a robust tool runner,
permissions and hooks, context management), for a learner who finished Course 2 (basic Python, LangGraph,
Claude tools, interrupts). Their goal is to become a Forward Deployed Engineer. Act as a patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` to create `.venv` and install `requirements.txt`. Keep `jiter==0.18.0`: newer jiter
   builds are blocked by Windows Smart App Control on some PCs. If venv creation fails with "ensurepip",
   the folder path is too long: move the course to a short path like C:\LangGraph.
2. Confirm: `.\.venv\Scripts\python solutions\module1_agent_loop.py` prints `[PASS]` lines.
3. Tell the learner to open `course.html` in Chrome.

## Course layout
- `workspace/`: the files the agent works on (fictional coffee shop). Self-checks use a temporary copy
  (`scratch_workspace()`); fake/live chat modes change the real files.
- `moduleN_*/LESSON.md` + `exercise.py` (TODOs; bottom part = self-check / `fake` / `live`).
- Self-check uses `FakeClaude`; `fake` uses `PretendHarnessClaude` (free, rule-based); `live` needs
  `ANTHROPIC_API_KEY` in `.env` and costs money: ask before running live mode. The learner has no key.
- `harness_library.py`: ready-made Modules 1-4 (doubles as a solution). `course_helpers.py`: `call_claude()`,
  the workspace tools, the fakes. `solutions/`: reference answers.
- `course.html`: rebuild with `.\.venv\Scripts\python build_site.py`.

## How to help
- When an exercise fails: run the self-check, read the error, and **explain what's wrong and point to the
  line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` or `harness_library.py` unless they ask for the solution.
- Connect explanations to earlier ideas (reducers, routers, interrupt, tool_use/tool_result pairs) and to
  how Claude Code does the same thing (permission rules, hooks, compaction).
- Never edit the part of an exercise below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after
  progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
