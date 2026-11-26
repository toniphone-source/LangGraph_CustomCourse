# Module 2: Loading skills on demand (20 min)

Now the agent gets the **catalog** in its system prompt and one tool, **`load_skill`**. When a
question matches a skill's description, Claude calls `load_skill("returns-helper")`, your graph
answers with that skill's instructions, and Claude follows them.

```
                 ┌───────────────────┐
                 ▼                   │   tools: load_skill(name) → the skill's instructions
START ──► [ agent ] ─────────────► [ tools ]          and remember: loaded += [name]
              │
              └──► END
```

It's the agent loop from Course 2. The new part is **what the tool returns**: not data, but
**instructions** that change how Claude behaves for the rest of the conversation.

## The system prompt: base + catalog

```python
def build_system_prompt(catalog):
    return (f"{BASE_SYSTEM}\n\nYou have these skills. When a request matches one, load it with the "
            f"load_skill tool first, then follow its instructions.\n{catalog_text(catalog)}")
```

The catalog is in the prompt **every** time; the instructions only arrive when loaded.

## Why the instructions come back as a tool result

A tool result becomes part of `state["messages"]`. So once a skill is loaded, its instructions
stay in the conversation, and Claude keeps following them in later turns (with a checkpointer,
even across questions). Loading is a one-time cost per conversation.

## Remembering what's loaded: a second list in the state

```python
class State(TypedDict):
    messages: Annotated[list, operator.add]
    loaded: Annotated[list, operator.add]      # names of the skills loaded so far
```

`tools` returns `{"messages": [...], "loaded": ["returns-helper"]}` when it loads something new.
That gives you a clean answer to *"which skills are active?"*, and Module 3 uses it to decide
**which tools to offer**.

## Three cases the tools node must handle

| Claude asks for | Your tool result |
|---|---|
| a skill that exists and isn't loaded | its `instructions`, and add the name to `loaded` |
| a skill that's **already loaded** | `"returns-helper is already loaded."`, no need to send it twice |
| a skill that **doesn't exist** | `"Unknown skill 'pizza'. Skills: brand-voice, ..."` with `"is_error": True` |

The error case lists the real skills, so Claude can recover by itself. A good error message
tells the model what it *can* do.

---

## ✏️ Your task

Build the on-demand skill agent in [exercise.py](exercise.py). The catalog comes ready-made from
`skills_library.py` (your Module 1 work).

```powershell
.\.venv\Scripts\python module2_load_on_demand\exercise.py          # self-check (free)
.\.venv\Scripts\python module2_load_on_demand\exercise.py fake     # chat, free pretend Claude
.\.venv\Scripts\python module2_load_on_demand\exercise.py live     # real Claude (needs an API key)
```

In fake mode, try *"I want to return a bag"* and *"Write an email to a customer"*. The chat prints
`[loaded: ...]` after each answer. Then ask *"What's the weather?"*: no skill matches, so none loads.

**Bonus 2:** print how many characters of instructions are loaded in the conversation so far, next to
`[loaded: ...]`. Compare it with the total of all skills.
