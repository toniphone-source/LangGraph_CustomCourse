# Module 1: Your first agent with query() (20 min)

In Courses 2–6 you built the agent loop yourself: call Claude, run the tools, send the results back, stop
when it's done. The **Claude Agent SDK** is Claude Code packaged as a Python library: the whole loop, the
built-in tools (`Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash`, `WebFetch`…), permissions, hooks,
subagents and context management. You describe the agent with **options**; Claude Code runs it.

```
query(prompt, options) ──async for──►  SystemMessage    subtype "init": tools, model, working folder
                                       AssistantMessage [ToolUseBlock Read(menu.md)]
                                       UserMessage      [ToolResultBlock "# Cerro Verde Coffee: menu ..."]
                                       AssistantMessage [TextBlock "An espresso is $2.50."]
                                       ResultMessage    subtype "success", num_turns 2, total_cost_usd, result
```

## First: `async` in 2 minutes

The SDK is **asynchronous**: while Claude is thinking, your program could do other work. Three new words:

```python
import asyncio

async def main():                 # "async def": this function can wait for slow things
    async for message in query(prompt="Read menu.md", options=options):   # get messages one by one, as they arrive
        print(message)

asyncio.run(main())               # start the async world from normal Python
```

- An `async def` function must be **awaited**: `result = await collect(...)`, never just `collect(...)`.
- `await` and `async for` only work **inside** an `async def`.
- `asyncio.run(...)` starts it all once, at the bottom of the file. The exercises do that part for you.

## Options describe the agent

```python
ClaudeAgentOptions(
    cwd=str(WORKSPACE),             # the agent's working folder: its "project"
    system_prompt=SYSTEM,
    model=MODEL,
    tools=["Read", "Glob", "Grep"],          # which built-in tools EXIST for Claude
    allowed_tools=["Read", "Glob", "Grep"],  # which ones run WITHOUT asking (Module 3)
    max_turns=6,                             # the step budget from Course 6, built in
)
```

`tools` and `allowed_tools` are different layers. **`tools` = availability**: a tool that isn't listed
doesn't exist for Claude, so it can't even try it. **`allowed_tools` = permission**: listed tools run
without asking; the others go through the permission checks of Module 3.

## The messages

Everything is a message: Claude's tool calls (`AssistantMessage` with `ToolUseBlock`), the tool results
(`UserMessage` with `ToolResultBlock`), its text, and at the very end **one `ResultMessage`** with the
final answer (`.result`), how many turns it took, what it cost, and `subtype` (`"success"`, or an error
like `"error_max_turns"`).

## Free practice: the pretend Claude Code

The real SDK starts a Claude Code process and talks to it over a stream of JSON messages. `query()` also
accepts a **`transport`**: whatever sits on the other end of that stream. The course gives you
`PretendClaudeCode`, a free stand-in that speaks the same protocol: your options, tools, hooks and
callbacks all run for real, inside the real SDK. Only Claude's choices are fake (it matches words).
`transport=None` means the real Claude Code.

---

## ✏️ Your task

In [exercise.py](exercise.py): `make_options`, the `async` function `collect`, and `summarize`.

```powershell
.\.venv\Scripts\python module1_first_query\exercise.py          # self-check (free)
.\.venv\Scripts\python module1_first_query\exercise.py fake     # chat, free
```

In fake mode try `read menu.md`, then `which files are there? list them`, then `please run 'del menu.md'`:
no `Bash` in `tools`, so the agent can't run anything, whatever you ask.

**Bonus 1:** print the `SystemMessage`'s `data["tools"]` at the start of each run: the list of tools this
agent really has.
