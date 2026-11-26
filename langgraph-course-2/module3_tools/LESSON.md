# Module 3: Tools, the agent loop (20 min)

## Why tools?

Claude knows a lot, but it **can't see your data** (your shop's prices, your files, today's
orders), and it's not a calculator. **Tools** fix that: you write Python functions, describe
them to Claude, and Claude can **ask you to run them**.

Claude never runs your code itself. It sends a request ("please run `get_price` with
`product='coffee'`"), **your graph runs the function**, and you send the result back.

## Step 1: describe a tool

A tool description has a name, a sentence saying what it does, and the inputs it takes
(written as a JSON schema, which is just a dict that describes other dicts):

```python
GET_WEATHER = {
    "name": "get_weather",
    "description": "Get today's weather for a city.",
    "input_schema": {
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "City name, e.g. Santiago"},
        },
        "required": ["city"],
    },
}
```

Input types you'll use: `"string"` (text), `"number"` (any number), `"integer"` (whole number).

## Step 2: Claude asks for a tool

Send the tools along with the messages: `call_claude(client, messages, tools=[GET_WEATHER])`.
If Claude needs one, its reply contains a **`tool_use` block** instead of (or next to) text:

```python
{"type": "tool_use", "id": "toolu_01A", "name": "get_weather", "input": {"city": "Santiago"}}
```

## Step 3: you run it and send back a `tool_result`

Run the matching Python function, then add a **user** message containing a `tool_result`
with the **same id**:

```python
{"role": "user", "content": [
    {"type": "tool_result", "tool_use_id": "toolu_01A", "content": "Sunny, 24°C"},
]}
```

Then call Claude again with the longer conversation. Claude reads the result and either asks
for another tool or writes its final answer.

> **Rules worth remembering**
>
> - Claude may ask for **several tools in one reply**. Run them all and put **all** the results
>   in **one** user message.
> - `tool_use_id` must match the `id` of the request, so Claude knows which result is which.
> - `content` of a `tool_result` should be text: use `str(result)`.

## This is a loop, and you already know loops

"Call Claude → run tools → call Claude again → … until Claude stops asking" is exactly the
`while` loop from Course 1, Module 3. As a graph:

```
                 ┌──────────────┐
                 ▼              │
START ──► [ agent ] ──────► [ tools ]       agent = ask Claude
              │   wants a tool              tools = run the requested functions
              │
              └──► END   (no tool requested: Claude gave its final answer)
```

The router just looks at Claude's last message:

```python
def route(state):
    last = state["messages"][-1]
    if any(block["type"] == "tool_use" for block in last["content"]):
        return "tools"
    return END
```

**That's what an AI agent is:** a model in a loop, choosing tools until the job is done. You've
just built one from parts you already understood.

## Calling a function by its name

Claude sends the tool *name* as text. To run the right function, keep a dict from name to
function and use `**` to pass the input dict as keyword arguments:

```python
TOOL_FUNCTIONS = {"get_weather": get_weather}

block = {"name": "get_weather", "input": {"city": "Santiago"}}
result = TOOL_FUNCTIONS[block["name"]](**block["input"])   # same as get_weather(city="Santiago")
```

---

## ✏️ Your task

Build a **shop assistant** in [exercise.py](exercise.py) with two tools: `get_price` (done for
you, as an example) and `multiply` (you write its description). Then build the agent loop.

```powershell
.\.venv\Scripts\python module3_tools\exercise.py          # self-check
.\.venv\Scripts\python module3_tools\exercise.py fake     # chat with a free pretend Claude
.\.venv\Scripts\python module3_tools\exercise.py live     # chat with the real Claude (needs an API key)
```

Live, try: *"How much do 3 coffees cost?"* or *"What's cheaper, 4 teas or 2 cakes?"*. The live
mode prints each tool call, so you can watch the loop happen.

**Bonus 3:** add a third tool, `list_products`, that returns all product names. Ask Claude
live *"What do you sell?"*.
