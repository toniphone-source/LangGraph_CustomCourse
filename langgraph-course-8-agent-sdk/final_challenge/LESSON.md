# Final challenge: the shop operations agent (25 min, then homework)

Put it all together: the shop's custom tools, a subagent, hooks, the audit log and both limits. You add
three new parts and assemble the options.

```
tools       Read, Grep, Agent  +  shop server: get_price, place_order, check_stock (yours)
subagent    "stock-keeper" (yours): only check_stock
hooks       PreToolUse   no_huge_orders (yours, matcher "mcp__shop__place_order")
            PreToolUse   protect_secrets  ·  PostToolUse audit      (Module 3)
limits      max_turns 8 · max_budget_usd 0.10
```

## The twist: a pre-approved tool

This time `place_order` **is** in `allowed_tools`: the shop wants orders to go through without a question.
Remember the order of the checks: an allowed tool **never reaches `can_use_tool`**. So the only thing that
can stop an order of 300 lattes is a **hook**, because hooks run first, for every call, allowed or not.

```python
HookMatcher(matcher="mcp__shop__place_order", hooks=[no_huge_orders])   # only for this tool
```

That's the design rule to remember from this course: **put rules that must always hold in hooks**, and use
`allowed_tools` / `can_use_tool` for convenience and for asking.

## Built by hand vs configured

| What | Course 6 (your harness) | Course 8 (Agent SDK) |
|---|---|---|
| the loop | `agent ⇄ tools` graph | `query()` |
| a step budget | `MAX_STEPS` + `budget` node | `max_turns` |
| a money budget | `cost_dollars()` | `max_budget_usd` |
| tools | registry + `run_tool` | built-ins + `@tool` / `create_sdk_mcp_server` |
| rules | `PERMISSIONS` | `allowed_tools` / `disallowed_tools` / permission modes |
| asking the user | `interrupt()` | `can_use_tool` |
| hooks | `PRE_HOOKS` / `POST_HOOKS` | `hooks={"PreToolUse": ..., "PostToolUse": ...}` |
| context | your `compact` node | automatic compaction |
| specialists | Course 3 router + subgraphs | `agents={...}` + the `Agent` tool |

At a customer, you'll often start with the SDK (fast, batteries included) and drop to your own LangGraph
harness when you need a control flow the SDK doesn't give you. Now you can do both.

---

## ✏️ Your task

In [exercise.py](exercise.py): `check_stock`, `SHOP_OPS`, `no_huge_orders`, `AGENTS` and `make_options`.

```powershell
.\.venv\Scripts\python final_challenge\exercise.py          # self-check (free)
.\.venv\Scripts\python final_challenge\exercise.py fake     # chat, free
```

## Homework ideas

1. **Live run.** With an API key, run `live` and compare the real Claude's choices with the pretend one.
   Does it delegate to the stock-keeper without being told to?
2. **A reviewer subagent** with only `Read`, which checks `notes/` for anything that sounds like a discount
   before the main agent answers.
3. **Structured output:** look up `output_format` in `ClaudeAgentOptions` and make the final answer a JSON
   order summary, then evaluate it with your Course 7 graders.
