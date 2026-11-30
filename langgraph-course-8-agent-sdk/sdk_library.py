"""
Ready-made versions of Modules 1-4, so later modules (and the final challenge) can build on them.
Treat it like a solution: don't read it before you've done those modules yourself.
"""
import json
import pathlib

from claude_agent_sdk import (AgentDefinition, AssistantMessage, ClaudeAgentOptions, HookMatcher, PermissionResultAllow,
                              PermissionResultDeny, ResultError, ResultMessage, ToolUseBlock, create_sdk_mcp_server, query,
                              tool)

from course_helpers import MODEL, WORKSPACE

SYSTEM = "You are the assistant of Cerro Verde Coffee. You can use the shop's files in your working folder. Answer briefly."


# ---------------------------------------------------------------------------
# Module 1: query() and its messages
# ---------------------------------------------------------------------------
async def collect(prompt, options, transport=None):
    messages = []
    async for message in query(prompt=prompt, options=options, transport=transport):
        messages.append(message)
    return messages


def summarize(messages):
    tools_used = [b.name for m in messages if isinstance(m, AssistantMessage) for b in m.content if isinstance(b, ToolUseBlock)]
    result = next((m for m in messages if isinstance(m, ResultMessage)), None)
    if result is None:
        return {"tools_used": tools_used, "answer": None, "turns": 0, "cost": 0.0, "ok": False}
    return {"tools_used": tools_used, "answer": result.result, "turns": result.num_turns,
            "cost": result.total_cost_usd or 0.0, "ok": result.subtype == "success"}


# ---------------------------------------------------------------------------
# Module 2: custom tools
# ---------------------------------------------------------------------------
PRICES = {"espresso": 2.50, "latte": 3.80, "cappuccino": 3.60, "croissant": 2.20, "beans": 9.90}
ORDERS = []


def text_result(text, is_error=False):
    result = {"content": [{"type": "text", "text": text}]}
    if is_error:
        result["is_error"] = True
    return result


@tool("get_price", "Get the price of one product, in dollars.", {"product": str})
async def get_price(args):
    product = args["product"].lower().strip()
    if product not in PRICES:
        return text_result(f"No product called {product!r}. Products: {', '.join(PRICES)}", is_error=True)
    return text_result(f"{product}: ${PRICES[product]:.2f}")


@tool("place_order", "Place an order for a product. Only after the customer confirmed it.",
      {"type": "object", "properties": {"product": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}},
       "required": ["product", "quantity"]})
async def place_order(args):
    product, quantity = args["product"].lower().strip(), args["quantity"]
    if product not in PRICES:
        return text_result(f"No product called {product!r}. Products: {', '.join(PRICES)}", is_error=True)
    if not isinstance(quantity, int) or quantity < 1:
        return text_result("quantity must be a whole number of at least 1", is_error=True)
    ORDERS.append((product, quantity))
    return text_result(f"Order #{1000 + len(ORDERS)}: {quantity} x {product} = ${quantity * PRICES[product]:.2f}")


SHOP = create_sdk_mcp_server(name="shop", version="1.0.0", tools=[get_price, place_order])


# ---------------------------------------------------------------------------
# Module 3: permissions and hooks
# ---------------------------------------------------------------------------
AUDIT = []


def ask_user(question):
    return input(question)


def inside(folder, file_path):
    """True when file_path (relative to the workspace, or absolute) is inside workspace/<folder>/."""
    path = pathlib.Path(str(file_path))
    path = (path if path.is_absolute() else WORKSPACE / path).resolve()
    return (WORKSPACE / folder).resolve() in path.parents


async def approve(tool_name, input_data, context):
    if tool_name == "Write":
        if inside("notes", input_data.get("file_path", "")):
            return PermissionResultAllow()
        return PermissionResultDeny(message="I may only write files inside notes/")
    if tool_name == "mcp__shop__place_order" and input_data.get("quantity", 0) > 5:
        return PermissionResultDeny(message="Orders of more than 5 items need a manager")
    answer = ask_user(f"Allow {tool_name} {json.dumps(input_data)}? (y/n) ")
    if answer.strip().lower() in ("y", "yes"):
        return PermissionResultAllow()
    return PermissionResultDeny(message="The user said no")


def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


async def protect_secrets(input_data, tool_use_id, context):
    tool_input = input_data["tool_input"]
    target = " ".join(str(tool_input.get(k, "")) for k in ("file_path", "path", "pattern", "command"))
    if "secrets" in target:
        return deny("secrets/ is off limits")
    if input_data["tool_name"] == "Bash" and tool_input.get("command", "").strip().startswith("rm "):
        return deny("Deleting files is not allowed")
    return {}


async def audit(input_data, tool_use_id, context):
    AUDIT.append(f"{input_data['tool_name']} {json.dumps(input_data['tool_input'])}")
    return {}


HOOKS = {"PreToolUse": [HookMatcher(hooks=[protect_secrets])], "PostToolUse": [HookMatcher(hooks=[audit])]}


# ---------------------------------------------------------------------------
# Module 4: subagents, sessions and budgets
# ---------------------------------------------------------------------------
AGENTS = {
    "menu-checker": AgentDefinition(
        description="Checks the shop menu (menu.md) for items and prices. Use it for any question about the menu.",
        prompt="You check menu.md and answer with the exact items and prices you find there.",
        tools=["Read", "Grep"]),
}


def who_did_what(messages):
    return [f"{'subagent' if m.parent_tool_use_id else 'main'}: {b.name}"
            for m in messages if isinstance(m, AssistantMessage) for b in m.content if isinstance(b, ToolUseBlock)]


async def safe_collect(prompt, options, transport=None):
    messages = []
    try:
        async for message in query(prompt=prompt, options=options, transport=transport):
            messages.append(message)
    except ResultError as e:
        return messages, str(e)
    return messages, None


def base_options(**changes):
    """Module 3's options, as a starting point."""
    options = dict(cwd=str(WORKSPACE), system_prompt=SYSTEM, model=MODEL, tools=["Read", "Write", "Glob", "Grep", "Bash"],
                   mcp_servers={"shop": SHOP}, allowed_tools=["Read", "Glob", "Grep", "mcp__shop__get_price"],
                   can_use_tool=approve, hooks=HOOKS, permission_mode="default", max_turns=8)
    options.update(changes)
    return ClaudeAgentOptions(**options)
