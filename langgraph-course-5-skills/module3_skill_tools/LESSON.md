# Module 3: Skills that bring files and tools (25 min)

Instructions are level 2. Level 3 is what a skill **carries**:

- **Reference files** (`policy.md`, `rates.md`): long details the instructions point to. Claude reads
  them only when needed, with a `read_skill_file` tool.
- **Tools** (`tools.py`): Python functions the skill adds to the agent, like `calculate_shipping`.

## Tools that appear when a skill loads

Until now, an agent's tool list was fixed. Here it **depends on the state**:

```
before any skill loads:     tools = [load_skill, read_skill_file]
after load_skill("shipping-calculator"):
                            tools = [load_skill, read_skill_file, calculate_shipping]
```

```python
def tools_for(state):
    offered = [LOAD_SKILL_TOOL, READ_FILE_TOOL]
    for name in state.get("loaded", []):
        offered += [tool for tool, function in SKILL_TOOLS[name]]
    return offered
```

The `agent` node calls `tools_for(state)` on **every** call, so the moment `loaded` changes, the
next call to Claude includes the new tools. This is why Module 2 kept `loaded` in the state.

Why not offer every tool from the start? Same reason as the catalog: 3 skills with 10 tools each
would be 30 tool descriptions in every request, most of them irrelevant. Offering only the tools
of loaded skills keeps each request small and focused.

## How a skill's tools.py is loaded (done for you)

A skill's `tools.py` holds a `TOOLS` list (descriptions, as in Course 2) and one function per tool:

```python
TOOLS = [{"name": "calculate_shipping", "description": "...", "input_schema": {...}}]

def calculate_shipping(order_total, express=False):
    ...
```

`load_skill_tools(skill)` (ready-made in `skills_library.py`) imports that file and returns a list
of `(tool description, function)` pairs. `SKILL_TOOLS` holds them for every skill:

```python
SKILL_TOOLS = {"shipping-calculator": [(<calculate_shipping description>, <function>)],
               "brand-voice": [], "returns-helper": []}
```

## ⚠️ Safety: skills are code

- **Only use skills you trust.** A skill's `tools.py` is Python that runs on your computer, so treat
  installing a skill like installing a program.
- **Never let a file name escape the skill folder.** If Claude asks
  `read_skill_file("returns-helper", "../../.env")`, a naive version would happily read your API key.
  The safe version only accepts names from the skill's own file list:

```python
if filename not in skill["files"] or filename == "tools.py":
    return f"{skill_name} has no readable file {filename!r}. Files: ...", True   # (content, is_error)
```

Checking against a **list of allowed names** (an "allowlist") is much safer than trying to detect
every dangerous pattern like `..`.

## The tools node now has three kinds of tool

| Tool name | What `tools` does |
|---|---|
| `load_skill` | same as Module 2 |
| `read_skill_file` | `read_skill_file(loaded, skill, filename)` → content or an error |
| anything else | find the function among the **loaded** skills' tools and run it. Not found → error: `"Tool 'x' is not available. Load its skill first."` |

---

## ✏️ Your task

Add skill files and skill tools in [exercise.py](exercise.py). `route` and `build_graph` are done
for you (they're the same as Module 2).

```powershell
.\.venv\Scripts\python module3_skill_tools\exercise.py          # self-check (free)
.\.venv\Scripts\python module3_skill_tools\exercise.py fake     # chat, free pretend Claude
.\.venv\Scripts\python module3_skill_tools\exercise.py live     # real Claude (needs an API key)
```

In fake mode, try *"How much is shipping for a 30 dollar order?"*, then *"And express shipping for
my 30 order?"*, then *"I want to return an opened bag"*. The chat prints every tool call, so you can
watch the skill load first and its tool appear afterwards.

**Bonus 3:** add an `unload_skill` tool that removes a skill from `loaded`, so its tools disappear
again. (Hint: `operator.add` can only add, so `loaded` needs a different reducer, or a separate
`unloaded` list that `tools_for` subtracts.)
