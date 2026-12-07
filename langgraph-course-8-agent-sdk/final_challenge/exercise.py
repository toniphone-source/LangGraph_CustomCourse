"""
Final challenge: the shop operations agent
    tools:     Read, Grep, Agent  +  shop server: get_price, place_order, check_stock (yours)
    subagent:  "stock-keeper" (yours): only check_stock
    hooks:     PreToolUse  no_huge_orders (yours, matcher "mcp__shop__place_order")
               PreToolUse  protect_secrets (Module 3)       PostToolUse audit (Module 3)
    limits:    max_turns 8, max_budget_usd 0.10

    place_order is in allowed_tools here (no question asked), so can_use_tool would never see it:
    your hook is the only thing that can stop a huge order.

Self-check (free, pretend Claude Code):  .venv/Scripts/python final_challenge/exercise.py
Chat (free, pretend Claude Code):       .venv/Scripts/python final_challenge/exercise.py fake
Live (real Claude Code, costs money):   .venv/Scripts/python final_challenge/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import asyncio
from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions, HookMatcher, create_sdk_mcp_server, tool
from course_helpers import MODEL, WORKSPACE, PretendClaudeCode, announce, show
from sdk_library import (AUDIT, ORDERS, SYSTEM, audit, deny, get_price, place_order, protect_secrets, safe_collect,
                         summarize, text_result, who_did_what)

STOCK = {"espresso": 99, "latte": 99, "cappuccino": 99, "croissant": 12, "beans": 0}
# -----------------------------------------------------------------------------


# TODO 1: a new tool. @tool("check_stock", "How many of a product are left in stock.", {"product": str})
#   product = args["product"].lower().strip()
#   unknown -> text_result(f"No product called {product!r}. Products: {', '.join(STOCK)}", is_error=True)
#   0 left  -> text_result(f"{product}: sold out")
#   else    -> text_result(f"{product}: {STOCK[product]} left")
async def check_stock(args):
    pass

# TODO 2: one server with all three shop tools:
#   SHOP_OPS = create_sdk_mcp_server(name="shop", version="1.0.0", tools=[get_price, place_order, check_stock])
SHOP_OPS = None


# TODO 3: a PreToolUse hook. async def no_huge_orders(input_data, tool_use_id, context):
#   quantity = input_data["tool_input"].get("quantity", 0); more than 20 -> deny("Orders of more than 20 items need the owner")
#   otherwise {}. (deny() is ready-made from Module 3.) You'll register it with matcher="mcp__shop__place_order",
#   so it only runs for that tool.
async def no_huge_orders(input_data, tool_use_id, context):
    pass


# TODO 4: the subagent. AGENTS = {"stock-keeper": AgentDefinition(description=..., prompt=..., tools=["mcp__shop__check_stock"])}
#   Write a description that says WHEN to use it (stock questions) and a short prompt.
AGENTS = {}


# TODO 5: make_options() -> ClaudeAgentOptions with everything:
#   cwd=str(WORKSPACE), system_prompt=SYSTEM, model=MODEL, max_turns=8, max_budget_usd=0.10,
#   tools=["Read", "Grep", "Agent"], mcp_servers={"shop": SHOP_OPS}, agents=AGENTS,
#   allowed_tools=["Read", "Grep", "Agent", "mcp__shop__get_price", "mcp__shop__place_order", "mcp__shop__check_stock"],
#   hooks={"PreToolUse": [HookMatcher(matcher="mcp__shop__place_order", hooks=[no_huge_orders]),
#                         HookMatcher(hooks=[protect_secrets])],
#          "PostToolUse": [HookMatcher(hooks=[audit])]}
def make_options():
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
async def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    from claude_agent_sdk import SdkMcpTool
    from course_helpers import arun_todo_tests, expect, ready_made, solution
    sol = solution("final_challenge")

    async def todo1():
        expect(isinstance(check_stock, SdkMcpTool) and check_stock.name == "check_stock",
               "put @tool(\"check_stock\", ...) on check_stock")
        tests = [("Croissant", "croissant: 12 left", False), ("beans", "beans: sold out", False),
                 ("mocha", f"No product called 'mocha'. Products: {', '.join(STOCK)}", True)]
        for product, text, is_error in tests:
            got = await check_stock.handler({"product": product})
            expect(got == text_result(text, is_error), f"check_stock({product!r}) should return {text_result(text, is_error)}, got {got}")
        return "check_stock: in stock, sold out, unknown"

    async def todo2():
        expect(isinstance(SHOP_OPS, dict) and SHOP_OPS.get("name") == "shop",
               "SHOP_OPS = create_sdk_mcp_server(name=\"shop\", version=\"1.0.0\", tools=[...three tools...])")
        return "one shop server with three tools"

    async def todo3():
        big = await no_huge_orders({"tool_name": "mcp__shop__place_order", "tool_input": {"product": "latte", "quantity": 30}}, "t", None)
        small = await no_huge_orders({"tool_name": "mcp__shop__place_order", "tool_input": {"product": "latte", "quantity": 20}}, "t", None)
        expect(big == deny("Orders of more than 20 items need the owner") and small == {},
               f"30 items should be denied and 20 allowed; got {big} and {small}")
        return "no_huge_orders denies more than 20 items"

    async def todo4():
        keeper = AGENTS.get("stock-keeper") if isinstance(AGENTS, dict) else None
        expect(isinstance(keeper, AgentDefinition) and keeper.tools == ["mcp__shop__check_stock"] and keeper.description,
               "AGENTS needs 'stock-keeper' with a description and tools=['mcp__shop__check_stock']")
        return "the stock-keeper subagent"

    async def todo5():
        with ready_made(globals(), SHOP_OPS=sol.SHOP_OPS, AGENTS=sol.AGENTS, no_huge_orders=sol.no_huge_orders):
            options = make_options()
        expect(isinstance(options, ClaudeAgentOptions) and options.agents is sol.AGENTS and options.max_budget_usd == 0.10,
               "make_options needs agents=AGENTS and max_budget_usd=0.10 (and the rest of the list)")
        ORDERS.clear()
        AUDIT.clear()
        runs = [("Order 30 lattes", "Blocked by hook: Orders of more than 20 items need the owner", ["main: mcp__shop__place_order"]),
                ("Order 2 lattes", "Order #1001: 2 x latte = $7.60", ["main: mcp__shop__place_order"]),
                ("Ask the stock-keeper about croissants", "croissant: 12 left", ["main: Agent", "subagent: mcp__shop__check_stock"]),
                ("Read secrets/api_keys.txt", "Blocked by hook: secrets/ is off limits", ["main: Read"])]
        for prompt, want, path in runs:
            messages, error = await safe_collect(prompt, options, PretendClaudeCode(options))
            s, who = summarize(messages), who_did_what(messages)
            expect(not error and want in (s["answer"] or "") and who == path,
                   f"{prompt!r}: expected {want!r} via {path}; got {s['answer']!r} via {who}" + (f" ({error})" if error else ""))
        expect(ORDERS == [("latte", 2)], f"only the 2-latte order should exist, ORDERS = {ORDERS}")
        return "the hook stops a huge order, a small one runs without asking, the stock-keeper answers, secrets/ stays closed"

    await arun_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4), (5, todo5)],
                          "Final challenge complete! Your shop ops agent has tools, hooks, a subagent and a budget.",
                          ".\\.venv\\Scripts\\python final_challenge\\exercise.py")


async def chat(pretend=True):
    options = make_options()
    announce(pretend)
    print("Try: 'order 30 lattes', 'order 2 lattes', 'ask the stock-keeper about beans', 'price of a cappuccino',\n"
          "'read secrets/api_keys.txt'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        seen = len(AUDIT)
        messages, error = await safe_collect(text, options, PretendClaudeCode(options) if pretend else None)
        for m in messages:
            show(m)
        for line in AUDIT[seen:]:
            print(f"   [audit] {line}")
        s = summarize(messages)
        print(f"Answer: {s['answer']}   [{s['turns']} turns, ${s['cost']:.3f}]" + (f"\n   ! {error}" if error else "") + "\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        asyncio.run(chat(pretend=False))
    elif "fake" in sys.argv[1:]:
        asyncio.run(chat(pretend=True))
    else:
        asyncio.run(check())
