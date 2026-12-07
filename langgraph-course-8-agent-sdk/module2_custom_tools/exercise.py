"""
Module 2: Custom tools
    @tool("get_price", ...)   async def get_price(args) -> {"content": [{"type": "text", "text": ...}]}
    @tool("place_order", ...) async def place_order(args) -> ... (or "is_error": True)
              │
              ▼
    SHOP = create_sdk_mcp_server(name="shop", tools=[get_price, place_order])      an MCP server inside YOUR process
              │
              ▼
    ClaudeAgentOptions(mcp_servers={"shop": SHOP},
                       allowed_tools=["mcp__shop__get_price", "mcp__shop__place_order"])   names: mcp__<server>__<tool>

Self-check (free, pretend Claude Code):  .venv/Scripts/python module2_custom_tools/exercise.py
Chat (free, pretend Claude Code):       .venv/Scripts/python module2_custom_tools/exercise.py fake
Live (real Claude Code, costs money):   .venv/Scripts/python module2_custom_tools/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import asyncio
from claude_agent_sdk import ClaudeAgentOptions, create_sdk_mcp_server, tool
from course_helpers import MODEL, WORKSPACE, PretendClaudeCode, announce, show
from sdk_library import collect, summarize   # Module 1, ready-made

SYSTEM = "You are the order assistant of Cerro Verde Coffee. Use the shop tools for prices and orders. Answer briefly."
PRICES = {"espresso": 2.50, "latte": 3.80, "cappuccino": 3.60, "croissant": 2.20, "beans": 9.90}
ORDERS = []                          # place_order adds (product, quantity) here


def text_result(text, is_error=False):
    """What a tool handler returns: a list of content blocks, plus is_error when it failed."""
    result = {"content": [{"type": "text", "text": text}]}
    if is_error:
        result["is_error"] = True
    return result
# -----------------------------------------------------------------------------


# TODO 1: the get_price tool. Put this decorator on the function:
#       @tool("get_price", "Get the price of one product, in dollars.", {"product": str})
#   The handler gets ONE dict (args). product = args["product"].lower().strip()
#   - unknown product -> text_result(f"No product called {product!r}. Products: {', '.join(PRICES)}", is_error=True)
#   - otherwise       -> text_result(f"{product}: ${PRICES[product]:.2f}")
#   EXAMPLE
#     await get_price.handler({"product": "Latte"})  -> {"content": [{"type": "text", "text": "latte: $3.80"}]}
async def get_price(args):
    pass


# TODO 2: the place_order tool. This one needs a full JSON Schema (an integer with a minimum):
#       @tool("place_order", "Place an order for a product. Only after the customer confirmed it.",
#             {"type": "object",
#              "properties": {"product": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}},
#              "required": ["product", "quantity"]})
#   - unknown product                    -> the same error as get_price
#   - quantity not an int, or below 1    -> text_result("quantity must be a whole number of at least 1", is_error=True)
#   - otherwise: ORDERS.append((product, quantity)) and
#     text_result(f"Order #{1000 + len(ORDERS)}: {quantity} x {product} = ${quantity * PRICES[product]:.2f}")
#   (check the input in the handler too: a schema guides Claude, it doesn't guarantee what you receive)
async def place_order(args):
    pass


# TODO 3: put both tools in an in-process MCP server:
#   SHOP = create_sdk_mcp_server(name="shop", version="1.0.0", tools=[get_price, place_order])
SHOP = None


# TODO 4: make_options() -> ClaudeAgentOptions with
#   cwd=str(WORKSPACE), system_prompt=SYSTEM, model=MODEL, max_turns=6,
#   tools=[]                              no built-in tools at all: only yours
#   mcp_servers={"shop": SHOP}            the key "shop" becomes part of the tool names
#   allowed_tools=["mcp__shop__get_price", "mcp__shop__place_order"]
def make_options():
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
async def check():
    """One test per TODO. Each runs on its own: it uses the ready-made version of the other TODOs."""
    from claude_agent_sdk import SdkMcpTool
    from course_helpers import Nok, arun_todo_tests, crash_line, expect, ready_made, solution
    sol = solution("module2_custom_tools")

    async def call(t, args):
        try:
            return await t.handler(args)
        except Exception as e:
            raise Nok(f"{t.name} {args} crashed: {type(e).__name__}: {e}{crash_line(e)}")

    async def todo1():
        expect(isinstance(get_price, SdkMcpTool) and get_price.name == "get_price",
               "put @tool(\"get_price\", ...) on the get_price function")
        tests = [({"product": "Latte"}, {"content": [{"type": "text", "text": "latte: $3.80"}]}),
                 ({"product": "mocha"}, {"content": [{"type": "text", "text": f"No product called 'mocha'. Products: {', '.join(PRICES)}"}],
                                         "is_error": True})]
        for args, want in tests:
            got = await call(get_price, args)
            expect(got == want, f"get_price {args} should return {want}\n       got {got}")
        return "get_price answers, and an unknown product is an error result that lists the products"

    async def todo2():
        expect(isinstance(place_order, SdkMcpTool) and place_order.name == "place_order",
               "put @tool(\"place_order\", ...) on the place_order function")
        schema = place_order.input_schema
        expect(isinstance(schema, dict) and schema.get("properties", {}).get("quantity", {}).get("minimum") == 1,
               "place_order needs the full JSON Schema with quantity {type: integer, minimum: 1}")
        ORDERS.clear()
        bad = "quantity must be a whole number of at least 1"
        tests = [({"product": "latte", "quantity": 2}, {"content": [{"type": "text", "text": "Order #1001: 2 x latte = $7.60"}]}),
                 ({"product": "latte", "quantity": 0}, {"content": [{"type": "text", "text": bad}], "is_error": True}),
                 ({"product": "latte", "quantity": 1.5}, {"content": [{"type": "text", "text": bad}], "is_error": True}),
                 ({"product": "pizza", "quantity": 1}, {"content": [{"type": "text", "text": f"No product called 'pizza'. Products: {', '.join(PRICES)}"}],
                                                        "is_error": True})]
        for args, want in tests:
            got = await call(place_order, args)
            expect(got == want, f"place_order {args} should return {want}\n       got {got}")
        expect(ORDERS == [("latte", 2)], f"only the valid order should be in ORDERS, got {ORDERS}")
        return "place_order checks the product and quantity, and records valid orders"

    async def todo3():
        expect(isinstance(SHOP, dict) and SHOP.get("type") == "sdk" and SHOP.get("name") == "shop",
               "SHOP = create_sdk_mcp_server(name=\"shop\", version=\"1.0.0\", tools=[get_price, place_order])")
        return "the shop MCP server"

    async def todo4():
        with ready_made(globals(), SHOP=sol.SHOP):
            options = make_options()
            expect(isinstance(options, ClaudeAgentOptions) and options.tools == [] and options.mcp_servers == {"shop": sol.SHOP}
                   and sorted(options.allowed_tools or []) == ["mcp__shop__get_price", "mcp__shop__place_order"]
                   and options.max_turns == 6,
                   "check tools=[], mcp_servers={'shop': SHOP}, allowed_tools (mcp__shop__...) and max_turns=6")
        sol.ORDERS.clear()
        s = summarize(await collect("What's the price of a latte and an espresso?", options, PretendClaudeCode(options)))
        expect(s["tools_used"] == ["mcp__shop__get_price", "mcp__shop__get_price"] and "3.80" in (s["answer"] or ""),
               f"asking two prices should call mcp__shop__get_price twice; got {s['tools_used']}, {s['answer']!r}")
        s = summarize(await collect("Order 3 croissants", options, PretendClaudeCode(options)))
        expect(sol.ORDERS == [("croissant", 3)], f"'Order 3 croissants' should place one order, the orders are {sol.ORDERS}")
        return f"Claude Code found your tools, and an order went all the way through: {s['answer']}"

    await arun_todo_tests([(1, todo1), (2, todo2), (3, todo3), (4, todo4)],
                          "Module 2 complete! Chat for free:  .\\.venv\\Scripts\\python module2_custom_tools\\exercise.py fake",
                          ".\\.venv\\Scripts\\python module2_custom_tools\\exercise.py")


async def chat(pretend=True):
    options = make_options()
    announce(pretend)
    print("Try: 'price of a latte and a cappuccino', 'price of a mocha', 'order 2 lattes'. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        messages = await collect(text, options, PretendClaudeCode(options) if pretend else None)
        for m in messages:
            show(m)
        print(f"Answer: {summarize(messages)['answer']}\n   [orders so far: {ORDERS}]\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        asyncio.run(chat(pretend=False))
    elif "fake" in sys.argv[1:]:
        asyncio.run(chat(pretend=True))
    else:
        asyncio.run(check())
