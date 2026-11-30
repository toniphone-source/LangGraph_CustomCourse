# Module 2: Custom tools (20 min)

Built-in tools work on files and commands. Your customer's agent needs **their** actions: look up a price,
place an order, open a ticket. In the SDK, you write them as Python functions and serve them from an
**MCP server that runs inside your own program**.

```
@tool("get_price", "Get the price of one product, in dollars.", {"product": str})
async def get_price(args):  ->  {"content": [{"type": "text", "text": "latte: $3.80"}]}
            │
SHOP = create_sdk_mcp_server(name="shop", version="1.0.0", tools=[get_price, place_order])
            │
ClaudeAgentOptions(mcp_servers={"shop": SHOP}, allowed_tools=["mcp__shop__get_price", ...])
```

## A tool = name + description + input schema + handler

Exactly the four parts of a tool in Course 2, written as a decorator:

```python
@tool("get_price", "Get the price of one product, in dollars.", {"product": str})
async def get_price(args):
    product = args["product"].lower().strip()
    ...
    return {"content": [{"type": "text", "text": f"{product}: ${PRICES[product]:.2f}"}]}
```

- The short schema `{"product": str}` is turned into JSON Schema for you. When you need more (a minimum,
  an enum, optional fields), pass a full JSON Schema dict instead, like `place_order` does.
- The handler is `async` and gets **one dict** of arguments.
- It returns `{"content": [blocks]}`. For a failure, add `"is_error": True`, and write a message Claude
  can act on (the product list), like your `run_tool` in Course 6. An uncaught exception also becomes an
  error result, but with a less helpful message.

## Tool names: `mcp__<server>__<tool>`

Claude Code sees your tools as `mcp__shop__get_price` and `mcp__shop__place_order`: `mcp__`, the key you
used in `mcp_servers`, two underscores, the tool name. Use those full names in `allowed_tools`, in hooks
and in `can_use_tool`.

`tools=[]` removes **all** built-in tools: this agent can only use yours. A small tool list makes the
agent more predictable, and easier to reason about for the customer's security team.

## Validate in the handler too

The schema guides Claude, but your handler is the last line of defense: check the product exists and the
quantity is a whole number ≥ 1 before you touch anything real.

---

## ✏️ Your task

In [exercise.py](exercise.py): the two tools, the server, and `make_options`.

```powershell
.\.venv\Scripts\python module2_custom_tools\exercise.py          # self-check (free)
.\.venv\Scripts\python module2_custom_tools\exercise.py fake     # chat, free
```

Try `price of a latte and a cappuccino` (two calls), `price of a mocha` (an error result with the product
list), `order 2 lattes` (an order, printed under `[orders so far]`).

**Bonus 2:** add `ToolAnnotations(readOnlyHint=True)` to `get_price`
(`@tool(..., annotations=ToolAnnotations(readOnlyHint=True))`). It tells Claude Code the tool changes
nothing, so it may run several of them in parallel.
