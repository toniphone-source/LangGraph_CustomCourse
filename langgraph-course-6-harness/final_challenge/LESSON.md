# Final challenge: your own mini Claude Code (25 min, then homework)

Time to put it all together. `harness_library.py` holds ready-made versions of everything from Modules
1–4. You add three new parts and assemble the harness:

```
START ──► [ compact ] ──► [ agent ] ──(tool_use, steps < 6)──► [ tools ] ─┐
                              ▲  │                              (guard)     │
                              │  └──(tool_use, steps = 6)──► [ budget ] ──► END
                              │  └──(no tool_use)──► END                    │
                              └─────────────────────────────────────────────┘
```

| Part | From | What it gives you |
|---|---|---|
| `stop_label`, `budget_results`, `cost_dollars` | Module 1 | the loop never runs away, and you know what it cost |
| `REGISTRY`, `run_tool` | Module 2 | 6 tools; errors become results |
| `guarded_tools`, `decide`, hooks | Module 3 | rules, approvals, redaction, audit log |
| `compact`, `estimate_tokens` | Module 4 | the history stays small |
| **`replace_in_file`** | **you** | small edits instead of rewriting whole files |
| **`MY_PERMISSIONS`** | **you** | your rules for the new tool |
| **`max_write_size`** | **you** | a hook that blocks huge writes |

## The new tool: `replace_in_file`

Claude Code edits files with **exact string replacement**: Claude names a piece of text (`old`) and what to
put there instead (`new`). The rule that makes it safe: **`old` must appear exactly once**. If it appears 0
times, Claude misremembered the file. If it appears 3 times, the edit is ambiguous. In both cases the tool
fails with a clear message, and Claude retries with a longer, unique `old`.

Raise a `ValueError` in the function. `run_tool` already turns exceptions into error results, so you don't
need any extra code for that.

## Your rules

Edits inside `notes/` are fine. Edits anywhere else (the menu, the to-do list) need your `y`. Deleting is
never allowed, and neither is reading `secrets/`.

---

## ✏️ Your task

Fill in the TODOs in [exercise.py](exercise.py): the tool and its spec, your registry, your rules, the hook,
the five short nodes and `build_graph`.

```powershell
.\.venv\Scripts\python final_challenge\exercise.py          # self-check (free)
.\.venv\Scripts\python final_challenge\exercise.py fake     # your mini Claude Code, free
```

In fake mode try: `change "Saturday" to "Sunday" in notes/ideas.md` (runs), `change "3.80" to "3.90" in
menu.md` (asks you), `delete todo.md` (denied), `list the files forever` (budget).

## Homework ideas

1. **Undo:** before every write, save the old file text into the state, and add an `undo` command to the chat.
2. **Per-tool budgets:** at most 3 writes per question, whatever the step budget says.
3. **Plan mode:** a flag in the state that turns every write into "ask", whatever the rules say (Claude Code
   has this too).
4. Look at Claude Code's settings (`/permissions`, hooks in `settings.json`) and map each one to the part of
   your harness that does the same job. You'll recognize most of them.
