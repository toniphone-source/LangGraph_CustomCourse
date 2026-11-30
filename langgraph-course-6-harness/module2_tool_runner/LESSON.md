# Module 2: A tool runner that never crashes (20 min)

In Module 1 the `tools` node was three lines: look up the function, call it, return the result. Ask it to
read a file that doesn't exist and **the whole graph crashes**. In a harness, a tool problem is never a
crash. It's an **error result** that Claude reads and reacts to: it tries another file, asks the user, or
explains what went wrong.

```
run_tool(name, args)
  ├─ unknown tool?       → "Unknown tool 'fly'. Available tools: ..."        is_error
  ├─ bad input?          → "Missing required input 'path'"                    is_error
  ├─ the function fails? → "FileNotFoundError: ... nope.md"                   is_error
  ├─ result too long?    → first 2000 characters + "[truncated: ...]"
  └─ otherwise           → the result
```

## A registry: one place that knows every tool

```python
REGISTRY = {
    "read_file": {"spec": SPECS["read_file"], "fn": read_file},
    ...
}
```

The **spec** is what Claude sees (name, description, input schema). The **fn** is what you run. Keeping them
together means that adding a tool is a single entry: the agent sends `[e["spec"] for e in REGISTRY.values()]`,
and the runner looks up `REGISTRY[name]["fn"]`.

## Check the input before you run anything

Claude follows the schema very well, but not perfectly. A missing key or a number where a string belongs
would otherwise reach your function and fail in some confusing way. `validate(spec, args)` checks the
`required` keys and the `type` of each value first, and returns a clear message:

```python
validate(SPECS["read_file"], {})            # "Missing required input 'path'"
validate(SPECS["read_file"], {"path": 42})  # "Input 'path' must be of type string, got int"
```

One Python trap: `isinstance(True, int)` is `True`, because `bool` is a kind of `int`. So check for `bool`
explicitly when you want a real integer.

## Errors Claude can act on

Compare these two tool results:

- `"Error"`: Claude can only guess what went wrong.
- `"Unknown tool 'fly'. Available tools: list_files, read_file, count_words, search_files"`: Claude can fix it.

A good error message says **what went wrong and what is possible instead**. You saw this in Course 5 too.

## Truncate big results

One `read_file` on a huge log could put 100,000 tokens into the context, and every later call in the
loop would pay for them again. Cut long results and **say that you cut them**, so Claude knows the text
isn't complete.

## Parallel tool calls

Claude can ask for several tools in **one** message (`read_file` ×3, say). The API expects **all** the
answers in **one** user message, in the same order. Splitting them across messages works badly: Claude
learns to stop asking for tools in parallel.

---

## ✏️ Your task

In [exercise.py](exercise.py): write the new `search_files` tool and its spec, build the `REGISTRY`, then
write `validate`, `run_tool` and the `tools` node.

```powershell
.\.venv\Scripts\python module2_tool_runner\exercise.py          # self-check (free)
.\.venv\Scripts\python module2_tool_runner\exercise.py fake     # chat, free pretend Claude
```

In fake mode try `read menu.md and nope.md`. Both reads are asked for together; one fails, the other works,
and the chat shows `[ok]` / `[error]` per result. Then try `search for "latte"`.

**Bonus 2:** add a timing column: measure how long each tool took (`time.perf_counter()`) and add
`" (12 ms)"` to the result text. Real harnesses log this to find slow tools.
