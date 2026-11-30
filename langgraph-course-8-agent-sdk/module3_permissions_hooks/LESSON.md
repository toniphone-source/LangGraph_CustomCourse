# Module 3: Permissions and hooks (25 min)

In Course 6 you built a guard: pre-hooks, allow/deny rules, asking the user, post-hooks, an audit log. The
SDK has the same pieces built in. Your job is to plug your code into the right places.

```
Claude asks for a tool ─► 1. PreToolUse hooks   protect_secrets()   can deny ANY call, even an allowed one
                          2. deny rules         disallowed_tools
                          3. permission mode    "default": no automatic approvals
                          4. allow rules        allowed_tools       approved, nothing else is asked
                          5. can_use_tool       approve()           allow / deny / ask the user
                          ...the tool runs...
                          PostToolUse hooks     audit()             sees input and result
```

That's the order Claude Code uses. Two consequences:

- **A hook runs before the allow rules.** `Read` is in `allowed_tools`, yet `protect_secrets` still stops
  `Read secrets/api_keys.txt`. Hooks are where you put rules that must **always** hold.
- **An allowed tool never reaches `can_use_tool`.** The SDK even warns you when you start the chat:
  `CanUseToolShadowedWarning: can_use_tool will not be invoked for: Read, Glob, Grep, ...`. That's
  intended here: reads are fine. Calls that need a decision (writes, orders) are left out of
  `allowed_tools` on purpose.

## `can_use_tool`: the decision for everything else

```python
async def approve(tool_name, input_data, context):
    ...
    return PermissionResultAllow()                       # run it
    return PermissionResultDeny(message="The user said no")   # Claude reads the message
```

Our rules: writes only inside `notes/`, no orders over 5 items, and for anything else **ask the user**.
In a web app, "ask the user" would be a button. Here it's `input()`.

## Hooks: your code at fixed events

```python
async def protect_secrets(input_data, tool_use_id, context):
    ...input_data["tool_name"], input_data["tool_input"]...
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": "deny", "permissionDecisionReason": "secrets/ is off limits"}}
    return {}          # no opinion: the normal checks continue

hooks={"PreToolUse": [HookMatcher(hooks=[protect_secrets])],     # no matcher: every tool
       "PostToolUse": [HookMatcher(hooks=[audit])]}
```

A `HookMatcher` can also take `matcher="Write|Edit"` (a pattern on the tool name) so the hook only runs
for some tools. You'll use that in the final challenge.

| Course 6 (you built it) | Agent SDK (you configure it) |
|---|---|
| `stay_in_workspace` pre-hook | `PreToolUse` hook |
| `PERMISSIONS["allow"]` / `["deny"]` | `allowed_tools` / `disallowed_tools` |
| `interrupt()` + y/n | `can_use_tool` callback |
| `redact_secrets` post-hook, audit log | `PostToolUse` hook |
| `MAX_STEPS` | `max_turns` |

---

## ✏️ Your task

In [exercise.py](exercise.py): `approve`, `deny` + `protect_secrets`, `audit`, and `make_options`.

```powershell
.\.venv\Scripts\python module3_permissions_hooks\exercise.py          # self-check (free)
.\.venv\Scripts\python module3_permissions_hooks\exercise.py fake     # chat, free
```

Try each: `read secrets/api_keys.txt` (hook), `order 9 lattes` (callback says no), `order 2 lattes`
(it asks you), `delete menu.md` (hook), `write notes/plan.md "open at 8"` (allowed by the callback),
`write menu.md "free coffee"` (denied by the callback).

**Bonus 3:** add a second `PostToolUse` hook that replaces anything like `sk-...` in a tool's output, using
`"updatedToolOutput"` in `hookSpecificOutput` (Course 6's `redact_secrets`, SDK style).
