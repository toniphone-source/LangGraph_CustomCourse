"""
Shared helpers for Course 8 (Claude Agent SDK). You don't need to edit this file, but reading it is encouraged!

- run_agent():  runs query() for you, either with the real Claude Code (live) or with PretendClaudeCode (fake)
- PretendClaudeCode: a free, rule-based stand-in for Claude Code. It plugs into the REAL SDK through
  query(..., transport=...) and speaks the same protocol as the real thing: it asks your can_use_tool
  callback, calls your hooks, calls your custom tools through their MCP server, starts your subagents,
  and streams the same message types. Only the "thinking" is fake: it picks tools by matching words.
- show(): prints any SDK message as one readable line
"""
import asyncio
import fnmatch
import json
import os
import pathlib
import re
import uuid

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ProcessError, ResultMessage, SystemMessage,
                              TextBlock, ToolResultBlock, ToolUseBlock, UserMessage, query)
from claude_agent_sdk._internal.transport import Transport

COURSE = pathlib.Path(__file__).resolve().parent
WORKSPACE = COURSE / "workspace"          # the folder the agent works in (its cwd)
MODEL = "claude-opus-5-5"                 # the model live mode asks for

# Words the pretend Claude recognizes as "things" when it fills in a tool's text inputs
VOCABULARY = ["espresso", "latte", "cappuccino", "beans", "mug", "croissant", "tea"]
BUILTIN_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Bash", "Agent"]
READ_ONLY = {"Read", "Glob", "Grep"}       # need no approval inside the working directory
PRETEND_COST_PER_TURN = 0.002              # fake dollars, so budgets can be tried for free


# ---------------------------------------------------------------------------
# Running an agent
# ---------------------------------------------------------------------------
def load_api_key() -> bool:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return True
    for folder in (COURSE, COURSE.parent):
        env_file = folder / ".env"
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                key, sep, value = line.partition("=")
                value = value.strip().strip('"').strip("'")
                if sep and key.strip() == "ANTHROPIC_API_KEY" and value:
                    os.environ["ANTHROPIC_API_KEY"] = value
                    return True
    return False


def announce(pretend):
    """Say which Claude Code runs. For live mode, load ANTHROPIC_API_KEY from .env so Claude Code can use it."""
    if pretend:
        print("Using the PRETEND Claude Code: free. It picks tools by matching your words.")
        return
    found = load_api_key()
    print("Using the REAL Claude Code: every question costs money."
          + ("" if found else "\nNo ANTHROPIC_API_KEY in .env, so Claude Code will try your own Claude Code login."))


async def run_agent(prompt, options, pretend=True, quiet=False):
    """Run one query() and return every message it produced. Prints each one unless quiet."""
    if not pretend and not load_api_key():
        print("Note: no ANTHROPIC_API_KEY found in .env. Claude Code will try your own Claude Code login.\n"
              "If that fails, add ANTHROPIC_API_KEY=sk-ant-... to a .env file. Live mode costs money.")
    transport = PretendClaudeCode(options) if pretend else None
    messages = []
    try:
        async for message in query(prompt=prompt, options=options, transport=transport):
            messages.append(message)
            if not quiet:
                show(message)
    except Exception as e:   # the SDK raises after an error result (max turns, budget, ...)
        if not quiet:
            print(f"   ! query() raised {type(e).__name__}: {str(e)[:160]}")
    return messages


def show(message):
    """One readable line per SDK message."""
    indent = "      " if getattr(message, "parent_tool_use_id", None) else "   "
    if isinstance(message, SystemMessage):
        print(f"{indent}[system:{message.subtype}]")
    elif isinstance(message, AssistantMessage):
        for b in message.content:
            if isinstance(b, TextBlock):
                print(f"{indent}Claude: {b.text}")
            elif isinstance(b, ToolUseBlock):
                print(f"{indent}-> tool_use {b.name}({json.dumps(b.input)[:120]})")
    elif isinstance(message, UserMessage) and isinstance(message.content, list):
        for b in message.content:
            if isinstance(b, ToolResultBlock):
                text = b.content if isinstance(b.content, str) else " ".join(
                    c.get("text", "") for c in (b.content or []) if isinstance(c, dict))
                flag = " (error)" if b.is_error else ""
                print(f"{indent}<- tool_result{flag}: {text[:140]!r}")
    elif isinstance(message, ResultMessage):
        cost = f"${message.total_cost_usd:.3f}" if message.total_cost_usd is not None else "?"
        print(f"   [result: {message.subtype}, {message.num_turns} turns, {cost}]")


# ---------------------------------------------------------------------------
# PretendClaudeCode: a fake Claude Code behind the SDK's Transport interface
# ---------------------------------------------------------------------------
def _stem(word):
    return word.lower().rstrip("s")


def _words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2]


def _rule_matches(rule, name, tool_input):
    """'Read', 'mcp__shop__*', 'Bash(rm *)', 'Write(notes/*)' style rules."""
    m = re.fullmatch(r"([\w*-]+)\((.*)\)", rule)
    if not m:
        return fnmatch.fnmatchcase(name, rule) if rule.startswith("mcp__") else rule == name
    tool, pattern = m.groups()
    if tool != name and not (tool in ("Edit", "Write") and name in ("Edit", "Write")):
        return False
    value = tool_input.get("command") or tool_input.get("file_path") or tool_input.get("subagent_type") or ""
    return fnmatch.fnmatchcase(str(value), pattern)


def _matcher_matches(matcher, name):
    if matcher in (None, "", "*"):
        return True
    try:
        return re.fullmatch(matcher, name) is not None
    except re.error:
        return matcher == name


class PretendClaudeCode(Transport):
    """Pretends to be the Claude Code process. The SDK writes JSON lines to us; we write JSON lines back."""

    SESSIONS = {}   # session_id -> list of earlier prompts (so resume works)

    def __init__(self, options: ClaudeAgentOptions, one_shot=True):
        self.options = options
        self.one_shot = one_shot
        self.cwd = pathlib.Path(options.cwd or WORKSPACE).resolve()
        self.out = asyncio.Queue()
        self.pending = {}
        self.counter = 0
        self.hooks = {}
        self.agents = {}
        self.mcp_tools = {}   # "mcp__shop__get_price" -> (server, tool name, description, schema)
        self.session_id = options.resume or str(uuid.uuid4())
        self.history = self.SESSIONS.setdefault(self.session_id, [])
        self.cost = 0.0
        self.closed = False

    # ---- Transport interface ----
    async def connect(self):
        pass

    def is_ready(self):
        return not self.closed

    async def end_input(self):
        pass

    async def close(self):
        if not self.closed:
            self.closed = True
            await self.out.put(None)

    async def read_messages(self):
        while True:
            item = await self.out.get()
            if item is None:
                return
            if isinstance(item, Exception):
                raise item
            yield item

    async def write(self, data):
        for line in data.splitlines():
            if not line.strip():
                continue
            msg = json.loads(line)
            if msg["type"] == "control_response":
                resp = msg["response"]
                future = self.pending.pop(resp["request_id"], None)
                if future and not future.done():
                    if resp.get("subtype") == "error":
                        future.set_exception(RuntimeError(resp.get("error", "error")))
                    else:
                        future.set_result(resp.get("response", {}))
            elif msg["type"] == "control_request":
                req = msg["request"]
                if req["subtype"] == "initialize":
                    self.hooks = req.get("hooks") or {}
                    self.agents = req.get("agents") or {}
                    await self._send({"type": "control_response", "response": {
                        "subtype": "success", "request_id": msg["request_id"], "response": {"commands": []}}})
                else:   # interrupt, set_permission_mode, ...: accept and ignore
                    await self._send({"type": "control_response", "response": {
                        "subtype": "success", "request_id": msg["request_id"], "response": {}}})
            elif msg["type"] == "user":
                content = msg["message"]["content"]
                prompt = content if isinstance(content, str) else " ".join(
                    b.get("text", "") for b in content if isinstance(b, dict))
                asyncio.get_running_loop().create_task(self._safe_turn(prompt))

    # ---- talking to the SDK ----
    async def _send(self, item):
        await self.out.put(item)

    def _id(self, prefix):
        self.counter += 1
        return f"{prefix}_{self.counter:02d}"

    async def _ask_sdk(self, request):
        """Send a control_request to the SDK (your Python code) and wait for its answer."""
        request_id = self._id("req")
        future = asyncio.get_running_loop().create_future()
        self.pending[request_id] = future
        await self._send({"type": "control_request", "request_id": request_id, "request": request})
        return await future

    async def _mcp(self, server, method, params=None, notify=False):
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        if not notify:
            message["id"] = self.counter + 1000
        reply = await self._ask_sdk({"subtype": "mcp_message", "server_name": server, "message": message})
        return (reply.get("mcp_response") or {}).get("result", reply.get("mcp_response"))

    async def _hooks(self, event, target, payload, tool_use_id=None):
        """Run every hook registered for this event whose matcher fits. Returns the combined outputs."""
        outputs = []
        for matcher in self.hooks.get(event, []):
            if not _matcher_matches(matcher.get("matcher"), target or ""):
                continue
            for callback_id in matcher.get("hookCallbackIds", []):
                data = {"session_id": self.session_id, "transcript_path": "", "cwd": str(self.cwd),
                        "permission_mode": self.options.permission_mode or "default",
                        "hook_event_name": event, **payload}
                outputs.append(await self._ask_sdk({"subtype": "hook_callback", "callback_id": callback_id,
                                                    "input": data, "tool_use_id": tool_use_id}) or {})
        return outputs

    # ---- one turn ----
    async def _safe_turn(self, prompt):
        try:
            await self._turn(prompt)
        except Exception as e:  # never hang the SDK: report the problem as an error result
            await self._result(f"error_during_execution", 0, f"PretendClaudeCode crashed: {type(e).__name__}: {e}")

    async def _turn(self, prompt):
        await self._load_mcp_tools()
        tools = self._available_tools(list(BUILTIN_TOOLS) + list(self.mcp_tools), self.options.tools)
        await self._send({"type": "system", "subtype": "init", "session_id": self.session_id, "cwd": str(self.cwd),
                          "tools": tools, "model": "pretend-claude-code", "agents": list(self.agents),
                          "mcp_servers": [{"name": s, "status": "connected"} for s in self._sdk_servers()],
                          "permissionMode": self.options.permission_mode or "default"})
        for out in await self._hooks("UserPromptSubmit", None, {"prompt": prompt}):
            if out.get("decision") == "block" or out.get("continue") is False:
                return await self._result("success", 0, f"(pretend) Prompt blocked by a hook: {out.get('reason', '')}")
        text, turns, stop = await self._agent_loop(prompt, tools, self.agents, parent=None)
        self.history.append(prompt)
        if stop:
            return await self._result(stop, turns, None)
        for out in await self._hooks("Stop", None, {"stop_hook_active": False}):
            pass
        await self._result("success", turns, text)

    async def _result(self, subtype, turns, text):
        is_error = subtype != "success"
        await self._send({"type": "result", "subtype": subtype, "duration_ms": 5 * max(turns, 1),
                          "duration_api_ms": 4 * max(turns, 1), "is_error": is_error, "num_turns": turns,
                          "session_id": self.session_id, "total_cost_usd": round(self.cost, 4),
                          "usage": {"input_tokens": 300 * max(turns, 1), "output_tokens": 60 * max(turns, 1)},
                          "result": text, "stop_reason": "end_turn"})
        if is_error:   # the real Claude Code exits with an error code after an error result
            await self.out.put(ProcessError("Command failed", exit_code=1))
        elif self.one_shot:
            await self.close()

    def _sdk_servers(self):
        servers = self.options.mcp_servers if isinstance(self.options.mcp_servers, dict) else {}
        return [name for name, cfg in servers.items() if isinstance(cfg, dict) and cfg.get("type") == "sdk"]

    async def _load_mcp_tools(self):
        if self.mcp_tools:
            return
        for server in self._sdk_servers():
            await self._mcp(server, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                                    "clientInfo": {"name": "pretend-claude-code", "version": "1.0"}})
            await self._mcp(server, "notifications/initialized", notify=True)
            listing = await self._mcp(server, "tools/list", {}) or {}
            for t in listing.get("tools", []):
                key = f"mcp__{re.sub(r'[^A-Za-z0-9_-]', '_', server)}__{t['name']}"
                self.mcp_tools[key] = (server, t["name"], t.get("description", ""), t.get("inputSchema", {}))

    def _available_tools(self, everything, only):
        disallowed = [r for r in (self.options.disallowed_tools or []) if "(" not in r]
        keep = []
        for name in everything:
            if name in BUILTIN_TOOLS and isinstance(only, list) and name not in only:
                continue
            if any(fnmatch.fnmatchcase(name, r) for r in disallowed):
                continue
            keep.append(name)
        return keep

    async def _agent_loop(self, prompt, tools, agents, parent, agent_type=None):
        """The loop: plan tool calls, make them one per turn, then answer. Returns (text, turns, stop)."""
        plan = self._plan(prompt, tools, agents)
        turns, notes = 0, []
        max_turns = self.options.max_turns if parent is None else None
        for name, tool_input in plan:
            if max_turns is not None and turns + 1 > max_turns:
                return None, turns, "error_max_turns"
            if self.options.max_budget_usd is not None and self.cost + PRETEND_COST_PER_TURN > self.options.max_budget_usd:
                return None, turns, "error_max_budget_usd"
            turns += 1
            self.cost += PRETEND_COST_PER_TURN
            tool_use_id = self._id("toolu_pretend")
            await self._assistant([{"type": "tool_use", "id": tool_use_id, "name": name, "input": tool_input}],
                                  parent, "tool_use")
            content, is_error, stop = await self._use_tool(name, tool_input, tool_use_id, parent, agent_type)
            await self._send({"type": "user", "session_id": self.session_id, "parent_tool_use_id": parent,
                              "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tool_use_id,
                                                                       "content": content, "is_error": is_error}]}})
            notes.append((name, content, is_error))
            if stop:
                return None, turns, "error_during_execution"
        turns += 1
        self.cost += PRETEND_COST_PER_TURN
        text = self._answer(prompt, notes, agent_type)
        await self._assistant([{"type": "text", "text": text}], parent, "end_turn")
        return text, turns, None

    async def _assistant(self, content, parent, stop_reason):
        await self._send({"type": "assistant", "session_id": self.session_id, "parent_tool_use_id": parent,
                          "message": {"id": self._id("msg"), "model": "pretend-claude-code", "role": "assistant",
                                      "content": content, "stop_reason": stop_reason,
                                      "usage": {"input_tokens": 300, "output_tokens": 60}}})

    # ---- permissions + running a tool (the order Claude Code uses) ----
    async def _use_tool(self, name, tool_input, tool_use_id, parent, agent_type):
        extra = {"agent_id": parent, "agent_type": agent_type} if parent else {}
        # 1. PreToolUse hooks
        decision, reason = None, ""
        for out in await self._hooks("PreToolUse", name, {"tool_name": name, "tool_input": tool_input,
                                                          "tool_use_id": tool_use_id, **extra}, tool_use_id):
            if out.get("continue") is False:
                return f"Stopped by hook: {out.get('stopReason', '')}", True, True
            specific = out.get("hookSpecificOutput") or {}
            if specific.get("updatedInput"):
                tool_input = specific["updatedInput"]
            d = specific.get("permissionDecision")
            rank = {"deny": 3, "ask": 2, "allow": 1}
            if d in rank and rank[d] > rank.get(decision, 0):
                decision, reason = d, specific.get("permissionDecisionReason", "")
        if decision == "deny":
            return f"Blocked by hook: {reason}", True, False
        # 2. deny rules (disallowed_tools)
        if any(_rule_matches(r, name, tool_input) for r in (self.options.disallowed_tools or [])):
            return f"Permission to use {name} has been denied.", True, False
        # 3-5. permission mode, allow rules, tools that need no approval
        mode = self.options.permission_mode or "default"
        inside = self._inside(tool_input.get("file_path") or tool_input.get("path") or str(self.cwd))
        approved = (decision == "allow" or mode == "bypassPermissions"
                    or (mode == "acceptEdits" and name in ("Write", "Edit") and inside)
                    or any(_rule_matches(r, name, tool_input) for r in (self.options.allowed_tools or []))
                    or (name in READ_ONLY and inside) or name == "Agent")
        # 6. can_use_tool callback
        if not approved:
            if mode == "dontAsk" or not self.options.can_use_tool:
                return f"Permission to use {name} was not granted (no allow rule, hook or can_use_tool approved it).", True, False
            answer = await self._ask_sdk({"subtype": "can_use_tool", "tool_name": name, "input": tool_input,
                                          "tool_use_id": tool_use_id, "permission_suggestions": [],
                                          **({"agent_id": parent} if parent else {})})
            if answer.get("behavior") != "allow":
                return answer.get("message") or f"The user denied {name}.", True, bool(answer.get("interrupt"))
            tool_input = answer.get("updatedInput") or tool_input
        # run it
        try:
            content, is_error = await self._run_tool(name, tool_input, tool_use_id)
        except Exception as e:
            content, is_error = f"{type(e).__name__}: {e}", True
        # PostToolUse hooks
        for out in await self._hooks("PostToolUse", name, {"tool_name": name, "tool_input": tool_input,
                                                           "tool_response": content, "tool_use_id": tool_use_id,
                                                           **extra}, tool_use_id):
            specific = out.get("hookSpecificOutput") or {}
            if specific.get("updatedToolOutput") is not None:
                content = specific["updatedToolOutput"]
            if specific.get("additionalContext"):
                content = f"{content}\n{specific['additionalContext']}"
        return content, is_error, False

    def _inside(self, path):
        try:
            p = pathlib.Path(path)
            p = (self.cwd / p).resolve() if not p.is_absolute() else p.resolve()
            return p == self.cwd or self.cwd in p.parents
        except (OSError, ValueError):
            return False

    async def _run_tool(self, name, tool_input, tool_use_id):
        if name in self.mcp_tools:
            server, tool_name, _, _ = self.mcp_tools[name]
            result = await self._mcp(server, "tools/call", {"name": tool_name, "arguments": tool_input}) or {}
            text = " ".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
            return text, bool(result.get("isError"))
        if name == "Agent":
            return await self._run_subagent(tool_input, tool_use_id)
        path = None
        if "file_path" in tool_input:
            path = pathlib.Path(tool_input["file_path"])
            path = path if path.is_absolute() else self.cwd / path
        if name == "Read":
            return path.read_text(encoding="utf-8"), False
        if name == "Write":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(tool_input.get("content", ""), encoding="utf-8")
            return f"File created successfully at: {path}", False
        if name == "Edit":
            text = path.read_text(encoding="utf-8")
            if tool_input["old_string"] not in text:
                return "String to replace not found in file.", True
            path.write_text(text.replace(tool_input["old_string"], tool_input["new_string"], 1), encoding="utf-8")
            return f"The file {path} has been updated.", False
        if name == "Glob":
            hits = sorted(p.relative_to(self.cwd).as_posix() for p in self.cwd.glob(tool_input.get("pattern", "*")) if p.is_file())
            return "\n".join(hits) or "No files found", False
        if name == "Grep":
            pattern, hits = tool_input.get("pattern", ""), []
            for p in sorted(self.cwd.rglob("*")):
                if p.is_file():
                    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                        if re.search(pattern, line, re.IGNORECASE):
                            hits.append(f"{p.relative_to(self.cwd).as_posix()}: {line.strip()}")
            return "\n".join(hits) or "No matches found", False
        if name == "Bash":
            return f"(pretend) Bash is simulated, nothing was run: {tool_input.get('command')}", False
        return f"Unknown tool {name}", True

    async def _run_subagent(self, tool_input, tool_use_id):
        agent_type = tool_input.get("subagent_type", "general-purpose")
        definition = self.agents.get(agent_type)
        if definition is None:
            return f"Agent type '{agent_type}' not found. Available agents: {', '.join(self.agents) or 'none'}", True
        for _ in await self._hooks("SubagentStart", agent_type, {"agent_id": tool_use_id, "agent_type": agent_type}):
            pass
        everything = [t for t in BUILTIN_TOOLS if t != "Agent"] + list(self.mcp_tools)
        tools = self._available_tools(everything, None)
        if definition.get("tools"):
            tools = [t for t in tools if t in definition["tools"]]
        text, _, stop = await self._agent_loop(tool_input.get("prompt", ""), tools, {}, parent=tool_use_id,
                                               agent_type=agent_type)
        for _ in await self._hooks("SubagentStop", agent_type, {"agent_id": tool_use_id, "agent_type": agent_type,
                                                                "stop_hook_active": False}):
            pass
        return text or "(subagent stopped)", bool(stop)

    # ---- the pretend "thinking": pick tools by matching words ----
    def _plan(self, prompt, tools, agents):
        low = prompt.lower()
        words = {_stem(w) for w in _words(prompt)}
        # a) delegate to a subagent the prompt names (or clearly describes)
        if "Agent" in tools:
            for name, definition in agents.items():
                desc_words = {_stem(w) for w in _words(definition.get("description", ""))[:8]}
                if name.lower() in low or name.lower().replace("-", " ") in low or len(words & desc_words) >= 2:
                    return [("Agent", {"subagent_type": name, "description": f"Ask {name}", "prompt": prompt})]
        plan = []
        # b) custom (MCP) tools whose name words appear in the prompt
        found = []
        for key, (_, tool_name, description, schema) in self.mcp_tools.items():
            if key not in tools:
                continue
            name_words = [_stem(w) for w in tool_name.split("_") if len(w) > 2 and w not in ("get", "the", "check", "place", "list", "make", "set")]
            positions = [m.start() for w in name_words for m in re.finditer(re.escape(w), low)]
            if positions:
                found.append((min(positions), key, schema))
        for _, key, schema in sorted(found):
            for args in self._fill(schema, prompt):
                plan.append((key, args))
        # c) built-in tools
        files = re.findall(r"[\w./-]+\.(?:md|txt|csv|json|py)", prompt)
        quoted = re.findall(r"['\"]([^'\"]+)['\"]", prompt)
        if any(w in low for w in ("delete", "remove")) and files and "Bash" in tools:
            plan.append(("Bash", {"command": f"rm {files[0]}"}))
        elif any(w in low for w in ("write", "create", "save")) and files and "Write" in tools:
            plan.append(("Write", {"file_path": files[0], "content": quoted[0] if quoted else f"(pretend) {prompt}\n"}))
        else:
            if any(w in low for w in ("list", "which files", "what files")) and "Glob" in tools:
                plan.append(("Glob", {"pattern": "*"}))
            for f in files:
                if "Read" in tools:
                    plan.append(("Read", {"file_path": f}))
            needle = quoted[0] if quoted else next((v for v in VOCABULARY if v in low), None)
            if any(w in low for w in ("search", "find", "mention")) and needle and "Grep" in tools:
                plan.append(("Grep", {"pattern": needle}))
            if any(w in low for w in ("run ", "execute")) and quoted and "Bash" in tools:
                plan.append(("Bash", {"command": quoted[0]}))
        return plan

    def _fill(self, schema, prompt):
        """Fill a tool's inputs from the prompt. One call per thing mentioned, if the tool takes one thing."""
        low = prompt.lower()
        props = schema.get("properties", {})
        numbers = [float(n) if "." in n else int(n) for n in re.findall(r"\d+(?:\.\d+)?", prompt)]
        things = sorted((v for v in VOCABULARY if v in low), key=low.index)   # in the order the prompt names them
        text_props = [p for p, s in props.items() if s.get("type") == "string" and not s.get("enum")]
        groups = [[t] for t in things] if len(text_props) == 1 and len(things) > 1 else [things]
        calls = []
        for group in groups:
            args, nums, pool = {}, list(numbers), list(group)
            for prop, spec in props.items():
                kind = spec.get("type")
                if spec.get("enum"):
                    args[prop] = next((o for o in spec["enum"] if str(o).lower() in low), spec["enum"][0])
                elif kind in ("number", "integer") and nums:
                    args[prop] = nums.pop(0)
                elif kind == "boolean":
                    args[prop] = prop.lower() in low
                elif kind == "string":
                    args[prop] = pool.pop(0) if pool else (re.findall(r"['\"]([^'\"]+)['\"]", prompt) or [prompt])[0]
            if all(r in args for r in schema.get("required", [])):
                calls.append(args)
        return calls

    def _answer(self, prompt, notes, agent_type):
        who = f"pretend {agent_type}" if agent_type else "pretend"
        if not notes:
            if "before" in prompt.lower() and self.history:
                return f"({who}) Earlier in this session you asked: {self.history[-1]!r}"
            return f"({who}) I don't have a tool for that, so I can only answer from memory: I'm not sure."
        parts = []
        for name, content, is_error in notes:
            short = str(content).replace("\n", " ")[:160]
            parts.append(f"{name.split('__')[-1]} failed: {short}" if is_error else f"{name.split('__')[-1]}: {short}")
        return f"({who}) " + " | ".join(parts)


# ---------------------------------------------------------------------------
# Self-check runner: one OK / NOK per TODO, each TODO tested on its own
# ---------------------------------------------------------------------------
import pathlib  # used by the self-check runner
import sys


class Nok(Exception):
    """Raised by a TODO's test when the answer isn't right yet; the message says what was expected."""


def expect(condition, message):
    """In a TODO's test: stop with NOK and this message when the condition is false."""
    if not condition:
        raise Nok(message)


class ready_made:
    """While one TODO is tested, use the ready-made version of the other TODOs it needs,
    so a mistake in TODO 2 can't make TODO 4 fail too.
        with ready_made(globals(), grade=ref.grade): ...   (put back afterwards)"""

    def __init__(self, namespace, **replacements):
        self.namespace, self.replacements, self.saved = namespace, replacements, {}

    def __enter__(self):
        self.saved = {name: self.namespace.get(name) for name in self.replacements}
        self.namespace.update(self.replacements)

    def __exit__(self, *exc):
        self.namespace.update(self.saved)
        return False


def crash_line(error):
    """Where in the learner's code a crash happened, e.g. ' (exercise.py line 79, in number_close)'."""
    import traceback
    frames = [f for f in traceback.extract_tb(error.__traceback__)
              if f.filename.endswith("exercise.py") and not f.name.startswith("todo")]
    return f" (exercise.py line {frames[-1].lineno}, in {frames[-1].name})" if frames else ""


def solution(module):
    """The reference answer of a module (solutions/<module>.py), so a TODO's test can borrow the
    other TODOs it builds on without depending on the learner's versions of them."""
    import importlib.util
    path = pathlib.Path(__file__).resolve().parent / "solutions" / f"{module}.py"
    spec = importlib.util.spec_from_file_location(f"solution_{module}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def as_tuple(value):
    """(passed, reason) answers may come back as a tuple or a list; anything else stays as it is."""
    return tuple(value) if isinstance(value, (tuple, list)) else value


def run_todo_tests(tests, done_message, how_to_run="exercise.py"):
    """Run one test per TODO and print [OK] or [NOK] for each. A failing TODO doesn't stop the others.
    tests: [(todo, test_function), ...]; a test returns a short note when the TODO is right, or raises Nok.
    Test a single TODO with:  exercise.py todo 3"""
    args = sys.argv[1:]
    only = args[args.index("todo") + 1] if "todo" in args and args.index("todo") + 1 < len(args) else None
    ran = ok = 0
    for todo, test in tests:
        if only is not None and str(todo) != only:
            continue
        ran += 1
        try:
            note = test()
            print(f"[OK]  TODO {todo}: {note}")
            ok += 1
        except Nok as e:
            print(f"[NOK] TODO {todo}: {e}")
        except Exception as e:
            print(f"[NOK] TODO {todo} crashed: {type(e).__name__}: {e}{crash_line(e)}")
    if not ran:
        print(f"There is no TODO {only} here. The TODOs are: {', '.join(str(t) for t, _ in tests)}")
        return
    print(f"\n{ok} of {ran} TODO{'s' if ran != 1 else ''} OK")
    if only is None and ok == ran:
        print("\n" + done_message)
    elif only is None:
        print(f"Fix the NOK ones and run again. To test one TODO only:  {how_to_run} todo <number>")


async def arun_todo_tests(tests, done_message, how_to_run="exercise.py"):
    """Like run_todo_tests, for an async self-check: a test may be an async function."""
    import inspect
    args = sys.argv[1:]
    only = args[args.index("todo") + 1] if "todo" in args and args.index("todo") + 1 < len(args) else None
    ran = ok = 0
    for todo, test in tests:
        if only is not None and str(todo) != only:
            continue
        ran += 1
        try:
            note = test()
            if inspect.isawaitable(note):
                note = await note
            print(f"[OK]  TODO {todo}: {note}")
            ok += 1
        except Nok as e:
            print(f"[NOK] TODO {todo}: {e}")
        except Exception as e:
            print(f"[NOK] TODO {todo} crashed: {type(e).__name__}: {e}{crash_line(e)}")
    if not ran:
        print(f"There is no TODO {only} here. The TODOs are: {', '.join(str(t) for t, _ in tests)}")
        return
    print(f"\n{ok} of {ran} TODO{'s' if ran != 1 else ''} OK")
    if only is None and ok == ran:
        print("\n" + done_message)
    elif only is None:
        print(f"Fix the NOK ones and run again. To test one TODO only:  {how_to_run} todo <number>")
