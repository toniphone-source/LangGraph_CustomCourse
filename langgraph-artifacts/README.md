# LangGraph visual explainers

Interactive pages that explain LangGraph visually. Open any `.html` file in a browser.

| Page | What it shows | Published version |
|---|---|---|
| [langgraph-state-graphs.html](langgraph-state-graphs.html) | State, nodes, edges, reducers, checkpointer and `interrupt()`, with a step-through of four example graphs | https://claude.ai/artifact/2eTeWsWdvEr2bWmMqfT8uy |
| [langgraph-agent-turn.html](langgraph-agent-turn.html) | How Claude's reply is structured, how it lands in `state["messages"]`, and why the agent code loops over messages and blocks | https://claude.ai/artifact/BrGMRwjVeNiMZUMjJSshEw |
| [agent-team-step-by-step.html](agent-team-step-by-step.html) | Course 3, Module 1: the router team, every Claude call, the team and shop-subgraph states, and the shop agent's tool loop | https://claude.ai/artifact/BUWXvQGHNxB8JuWfYgcAVg |

The published links are private to their owner until shared from the page's Share menu.

## Related courses in this repository

| Folder | Course |
|---|---|
| `langgraph-course/` | Course 1: graph basics (state, nodes, routers, loops, memory) |
| `langgraph-course-2/` | Course 2: Claude inside the graph (chat memory, tools, human approval) |
| `langgraph-course-3/` | Course 3: multi-agent teams and a web UI |
| `langgraph-course-4-rag/` | Course 4: RAG (chunking, search, grounded answers, agentic RAG) |
| `langgraph-course-5-skills/` | Course 5: Agent Skills (SKILL.md, loading on demand, skill tools) |

Each course has its own `README.md`, `setup.cmd` and `course.html`.
