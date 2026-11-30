# Module 3: Permissions and hooks (25 min)

Your agent can now write and delete files. Should it be allowed to, **every** time? A harness answers that
question with **rules**, not by hoping Claude behaves. This is exactly what Claude Code does with its
permission rules and hooks, and what a customer asks first: *"what can it break?"*

```
tool call ─► pre-hooks ─► rules ─► deny  ─► "Permission denied ..."     (Claude reads it)
             (can block)  deny,    ask   ─► interrupt(): you type y / n
                          allow    allow ─► run_tool() ─► post-hooks ─► result
                                  ...and every decision goes into state["audit"]
```

## Permission rules

```python
PERMISSIONS = {
    "deny":  ["delete_file", "read_file(secrets/*)"],
    "allow": ["list_files", "read_file", "count_words", "search_files", "write_file(notes/*)"],
}
```

- `"read_file"` matches every `read_file` call. `"read_file(secrets/*)"` matches only calls whose `path`
  matches the pattern (`fnmatch`, the same `*` you know from file names).
- **Deny wins.** `read_file` is allowed, but `read_file(secrets/api_keys.txt)` is denied, because deny
  rules are checked first.
- A call that matches **no rule** is not allowed or denied: the harness **asks the user**.

Claude Code uses the same idea, with rules like `Bash(rm *)` or `Edit(src/**)`.

## Hooks: your code at fixed points

A **hook** is a function the harness calls at a fixed moment, for *every* tool call:

| Hook | When | Can… | Our example |
|---|---|---|---|
| pre-hook | before the rules | block the call | `stay_in_workspace`: no `..`, no `C:\...` |
| post-hook | after the tool ran | change the result | `redact_secrets`: `sk-live-…` → `[REDACTED]` |

Rules say *which tools* may run. Hooks look at the *actual input and output*. `search_files("key")` is
allowed, but it would show the API keys from `secrets/`. The post-hook catches that, whatever tool found
them.

## Ask first, act after

`interrupt()` (Course 2, Module 4) pauses the graph until you answer. When you resume, **the node runs
again from the top**. So if the node had already written a file before asking, it would write it twice. The
safe shape:

1. **Decide** every call (hooks + rules): no side effects at all.
2. **Ask** once, about all the "ask" calls together.
3. **Act**: run the approved calls, apply post-hooks, write the audit lines.

## The audit log

`audit: Annotated[list, operator.add]` gets one line per call: `allow: read_file(path='menu.md')`,
`deny: delete_file(path='todo.md')`. When something goes wrong at a customer, the audit log is how you find
out what the agent did and why it was allowed to.

---

## ✏️ Your task

In [exercise.py](exercise.py): `rule_matches`, `decide`, the two hooks, and the three-phase `tools` node.
`run_tool` and `describe` come ready-made from `harness_library.py`.

```powershell
.\.venv\Scripts\python module3_permissions_hooks\exercise.py          # self-check (free)
.\.venv\Scripts\python module3_permissions_hooks\exercise.py fake     # chat, free pretend Claude
```

In fake mode try each of: `read secrets/api_keys.txt` (denied), `read ../course_helpers.py` (blocked),
`write notes/plan.md "open at 8"` (allowed), `write todo.md "rest"` (asks you), `search for "key"`
(redacted).

**Bonus 3:** add an `"ask"` list to `PERMISSIONS` that is checked after deny and before allow, so that
`write_file(notes/*)` can be allowed while `write_file(notes/prices*)` still asks.
