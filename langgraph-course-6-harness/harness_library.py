"""
Ready-made versions of Modules 1-4, so later modules (and the final challenge) can build on them.
Treat it like a solution: don't read it before you've done those modules yourself.
"""
import fnmatch
import json
import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import END
from langgraph.types import Overwrite, interrupt

from course_helpers import (FUNCTIONS, PRICE_PER_MTOK, SPECS, SUMMARY_REQUEST, call_claude, list_files, read_file,
                            text_of)

MAX_RESULT_CHARS = 2000


# ---------------------------------------------------------------------------
# Module 1: the loop and its budget
# ---------------------------------------------------------------------------
def stop_label(stop_reason):
    return {"end_turn": "done", "tool_use": ""}.get(stop_reason, stop_reason)


def wants_tools(message):
    return isinstance(message["content"], list) and any(b["type"] == "tool_use" for b in message["content"])


def budget_results(message, max_steps):
    return [{"type": "tool_result", "tool_use_id": b["id"], "is_error": True,
             "content": f"Not run: the step budget ({max_steps} Claude calls) ran out."}
            for b in message["content"] if b["type"] == "tool_use"]


def cost_dollars(state):
    return (state["input_tokens"] * PRICE_PER_MTOK["input"] + state["output_tokens"] * PRICE_PER_MTOK["output"]) / 1_000_000


# ---------------------------------------------------------------------------
# Module 2: the tool runner
# ---------------------------------------------------------------------------
def search_files(text):
    hits = [f"{path}: {line.strip()}" for path in list_files().splitlines()
            for line in read_file(path).splitlines() if text.lower() in line.lower()]
    return "\n".join(hits) if hits else f"No matches for {text!r}"


SEARCH_SPEC = {
    "name": "search_files",
    "description": "Find every line in the workspace files that contains some text (case-insensitive).",
    "input_schema": {"type": "object", "properties": {"text": {"type": "string", "description": "The text to look for"}},
                     "required": ["text"]},
}

REGISTRY = {name: {"spec": SPECS[name], "fn": FUNCTIONS[name]}
            for name in ("list_files", "read_file", "count_words", "write_file", "delete_file")}
REGISTRY["search_files"] = {"spec": SEARCH_SPEC, "fn": search_files}


def tool_specs(registry=None):
    return [entry["spec"] for entry in (registry or REGISTRY).values()]


def validate(spec, args):
    schema = spec["input_schema"]
    for key in schema.get("required", []):
        if key not in args:
            return f"Missing required input '{key}'"
    checks = {"string": lambda v: isinstance(v, str),
              "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
              "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
              "boolean": lambda v: isinstance(v, bool)}
    for key, value in args.items():
        wanted = schema.get("properties", {}).get(key, {}).get("type")
        if wanted in checks and not checks[wanted](value):
            return f"Input '{key}' must be of type {wanted}, got {type(value).__name__}"
    return None


def run_tool(name, args, registry=None):
    registry = registry or REGISTRY
    if name not in registry:
        return f"Unknown tool '{name}'. Available tools: {', '.join(registry)}", True
    problem = validate(registry[name]["spec"], args)
    if problem:
        return problem, True
    try:
        result = str(registry[name]["fn"](**args))
    except Exception as e:
        return f"{type(e).__name__}: {e}", True
    if len(result) > MAX_RESULT_CHARS:
        result = result[:MAX_RESULT_CHARS] + f"\n[truncated: showing {MAX_RESULT_CHARS} of {len(result)} characters]"
    return result, False


# ---------------------------------------------------------------------------
# Module 3: permissions and hooks
# ---------------------------------------------------------------------------
PERMISSIONS = {
    "deny": ["delete_file", "read_file(secrets/*)"],
    "allow": ["list_files", "read_file", "count_words", "search_files", "write_file(notes/*)"],
}


def describe(name, args):
    shown = ", ".join(f"{k}={str(v)[:30]!r}" for k, v in args.items())
    return f"{name}({shown})"


def rule_matches(rule, name, args):
    m = re.fullmatch(r"(\w+)\((.*)\)", rule)
    if not m:
        return rule == name
    tool, pattern = m.groups()
    return tool == name and fnmatch.fnmatch(str(args.get("path", "")), pattern)


def decide(name, args, permissions=None):
    permissions = permissions or PERMISSIONS
    if any(rule_matches(r, name, args) for r in permissions.get("deny", [])):
        return "deny"
    if any(rule_matches(r, name, args) for r in permissions.get("allow", [])):
        return "allow"
    return "ask"


def stay_in_workspace(name, args):
    path = str(args.get("path", ""))
    if ".." in re.split(r"[\\/]", path) or path.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", path):
        return {"block": "Paths must stay inside the workspace"}
    return None


def redact_secrets(name, args, result):
    return re.sub(r"sk-[A-Za-z0-9-]+", "[REDACTED]", result)


PRE_HOOKS = [stay_in_workspace]
POST_HOOKS = [redact_secrets]


def guarded_tools(messages_last, permissions=None, pre_hooks=None, post_hooks=None, registry=None):
    """Module 3's tools node as a function: decide everything first, ask once, then act."""
    pre_hooks = PRE_HOOKS if pre_hooks is None else pre_hooks
    post_hooks = POST_HOOKS if post_hooks is None else post_hooks
    calls = [b for b in messages_last["content"] if b["type"] == "tool_use"]
    verdicts = []
    for block in calls:
        name, args = block["name"], block["input"]
        blocked = next((out for hook in pre_hooks if (out := hook(name, args))), None)
        verdicts.append(("blocked", blocked["block"]) if blocked else (decide(name, args, permissions), ""))
    asks = [describe(b["name"], b["input"]) for b, (v, _) in zip(calls, verdicts) if v == "ask"]
    approved = False
    if asks:
        answer = interrupt({"question": "Allow these tool calls? (y/n)", "calls": asks})
        approved = str(answer).strip().lower() in ("y", "yes")
    results, audit = [], []
    for block, (verdict, reason) in zip(calls, verdicts):
        name, args = block["name"], block["input"]
        if verdict == "blocked":
            content, is_error, label = f"Blocked by hook: {reason}", True, "blocked"
        elif verdict == "deny":
            content, is_error, label = f"Permission denied: {name} is not allowed here", True, "deny"
        elif verdict == "ask" and not approved:
            content, is_error, label = f"The user declined {name}", True, "declined"
        else:
            content, is_error = run_tool(name, args, registry)
            for hook in post_hooks:
                content = hook(name, args, content)
            label = "allow" if verdict == "allow" else "approved"
        result = {"type": "tool_result", "tool_use_id": block["id"], "content": content}
        if is_error:
            result["is_error"] = True
        results.append(result)
        audit.append(f"{label}: {describe(name, args)}")
    return {"messages": [{"role": "user", "content": results}], "audit": audit}


# ---------------------------------------------------------------------------
# Module 4: context management
# ---------------------------------------------------------------------------
SUMMARY_PROMPT = (f"{SUMMARY_REQUEST}. Keep every file name, number, decision and open task, because you will "
                  "only see this summary from now on. Answer with the summary only.")


def estimate_tokens(messages):
    return len(json.dumps(messages, default=str)) // 4


def turn_finished(messages):
    return bool(messages) and messages[-1]["role"] == "assistant" and not wants_tools(messages[-1])


def compact(messages, client, token_limit):
    """Returns the state update for a compaction, or {} when none is needed."""
    question, history = messages[-1], messages[:-1]
    if estimate_tokens(history) <= token_limit or not turn_finished(history):
        return {}
    summary = text_of(call_claude(client, history + [{"role": "user", "content": SUMMARY_PROMPT}]))
    return {"messages": Overwrite([{"role": "user", "content":
                                    f"Summary of the conversation so far:\n{summary}\n\n{question['content']}"}]),
            "compactions": 1}
