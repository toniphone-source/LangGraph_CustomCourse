# Course 8 (Claude Agent SDK): instructions for Claude

This folder is a self-paced course on the Claude Agent SDK (Python `claude-agent-sdk`): `query()` and its
messages, custom tools with `@tool` + `create_sdk_mcp_server`, `can_use_tool`, hooks, subagents, sessions
and budgets. The learner finished Courses 1-6 (basic Python, LangGraph, a hand-built harness) and wants to
become a Forward Deployed Engineer. Act as a patient tutor.

## Setup (when asked to "set up the course", or when `.venv` doesn't exist yet)
1. Run `setup.cmd` to create `.venv` and install `requirements.txt` (`claude-agent-sdk` bundles its own
   Claude Code binary). If venv creation fails with "ensurepip", the folder path is too long: move the course
   to a short path like C:\LangGraph.
2. Confirm: `.\.venv\Scripts\python solutions\module1_first_query.py` prints `[OK]` lines.
3. Tell the learner to open `course.html` in Chrome.

## Course layout
- `workspace/`: the agent's working folder (cwd). Fake/live chat can change files there (Write).
- `moduleN_*/LESSON.md` + `exercise.py` (TODOs; bottom part = self-check / `fake` / `live`; everything is async).
- `course_helpers.py`: `PretendClaudeCode`, a free `Transport` for `query(..., transport=...)` that speaks the
  Claude Code control protocol: it calls the learner's hooks, `can_use_tool`, SDK MCP tools (real MCP
  handshake) and subagents, and emits real SDK message types. Its tool choice is rule-based, Bash is simulated,
  costs are fake ($0.002 per turn). Error results are followed by a ProcessError, so `query()` raises
  `ResultError` like the real CLI.
- `live` starts the real bundled Claude Code (needs `ANTHROPIC_API_KEY` in `.env`, or the learner's own
  Claude Code login) and costs money: ask before running it. The learner has no API key.
- `sdk_library.py`: ready-made Modules 1-4 (doubles as a solution). `solutions/`: reference answers.
- `course.html`: rebuild with `.\.venv\Scripts\python build_site.py`.
- Self-checks give one `[OK]` / `[NOK]` line per TODO, and each TODO is tested on its own (the test borrows the
  ready-made version of the TODOs it builds on). `exercise.py todo 3` tests only TODO 3. All OK prints "complete!".

## How to help
- When an exercise fails: run the self-check, read the error, and **explain what's wrong and point to the
  line**. Don't write the fix into their file unless they explicitly ask you to.
- Don't show or paste from `solutions/` or `sdk_library.py` unless they ask for the solution.
- `async`/`await` is new in this course: when they forget `await` (a coroutine object instead of a value) or use
  `async for` outside `async def`, explain it simply.
- Connect explanations to Course 6 (the same parts, built by hand) and to how Claude Code itself behaves.
- Never edit the part of an exercise below the "don't edit below this line" marker.

## Walkthroughs and "where you stand"
- `flows.json`: one "How it works" walkthrough per module (nodes, edges, and steps with the state at each step).
  `flow_section.py` renders it below each module's solution in `course.html`.
- `build_site.py` runs every exercise's self-check while building, and shows a "Where you stand" map on the start
  page. The walkthrough is collapsed (click "Show how it works") so it does not spoil the exercise. Rebuild after
  progress; `build_site.py --no-status` skips the checks.
- When the learner resumes, rebuild first, then point them to the last finished module's walkthrough.
