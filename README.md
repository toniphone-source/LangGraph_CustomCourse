# LangGraph Custom Course

A self-paced series of hands-on courses on building AI agents with [LangGraph](https://github.com/langchain-ai/langgraph) and Claude, for learners who know basic Python (variables, `if/else`, `while`).

Every exercise has a self-check, and everything runs **for free without an API key**: the self-checks use a fake Claude, and most modules have a `fake` chat mode with a rule-based pretend Claude. A real Anthropic API key is only needed for the optional `live` mode.

| Folder | Course | Topics |
|---|---|---|
| [langgraph-course](langgraph-course/) | 1 · Graph basics | state, nodes, edges, routers (if/else), loops (while), reducers, checkpointer memory |
| [langgraph-course-2](langgraph-course-2/) | 2 · Claude in the graph | LLM nodes, chat memory, tools and the agent loop, human approval with `interrupt()` |
| [langgraph-course-3](langgraph-course-3/) | 3 · Agent teams and a web UI | router + specialist agents, subgraphs, a Flask chat page with Approve/Decline |
| [langgraph-course-4-rag](langgraph-course-4-rag/) | 4 · RAG | chunking, hand-built search (word vectors, cosine similarity), grounded answers with citations, agentic RAG |
| [langgraph-course-5-skills](langgraph-course-5-skills/) | 5 · Agent Skills | `SKILL.md` folders, progressive disclosure, loading skills on demand, skills that bring tools |
| [langgraph-course-6-harness](langgraph-course-6-harness/) | 6 · Agent harness | step budgets and cost, a robust tool runner, permission rules, hooks, approvals, an audit log, context compaction, a mini Claude Code |
| [langgraph-course-7-evals](langgraph-course-7-evals/) | 7 · Evals | test cases and graders, trajectory checks, Claude as a judge and its calibration, comparing versions with a map-reduce graph and a release gate |
| [langgraph-course-8-agent-sdk](langgraph-course-8-agent-sdk/) | 8 · Claude Agent SDK | `query()`, custom tools as an in-process MCP server, `can_use_tool`, hooks, subagents, sessions and budgets (no LangGraph: the ready-made harness) |
| [langgraph-course-9-observability](langgraph-course-9-observability/) | 9 · Cost, speed and debugging | cost per call and per task, tracing, latency, debugging with checkpoint history and replay, caching and other cost levers measured on an eval, monitoring and alerts (about 4 hours) |
| [langgraph-artifacts](langgraph-artifacts/) | Visual explainers | interactive pages: state and graphs, inside an agent turn, the agent team step by step |

## Getting started

1. Install **Python 3.10+** and **VS Code**. Clone or unzip this repository into a **short path** (e.g. `C:\LangGraph`); very long Windows paths can break the setup.
2. Open a course folder, double-click **`setup.cmd`** (Windows) to create its `.venv`, then open **`course.html`** in a browser and click **Start here**.
3. Do the exercises in VS Code and run them from the course folder, for example:
   ```powershell
   .\.venv\Scripts\python module1_first_graph\exercise.py
   ```

Each course folder has its own `README.md` with the schedule and run modes, and a `CLAUDE.md` so Claude Code can set the course up and act as a tutor. Below each module's solution, `course.html` has a "Show how it works" step-through of the exercise.

Course 8 runs for free too: its pretend Claude Code plugs into the real Agent SDK through `query(..., transport=...)`.
