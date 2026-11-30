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
    from claude_agent_sdk import SdkMcpTool
    for name, t in (("get_price", get_price), ("place_order", place_order)):
        if not isinstance(t, SdkMcpTool) or t.name != name:
            print(f"[FAIL] TODO {1 if name == 'get_price' else 2}: put @tool(\"{name}\", ...) on the {name} function")
            return
    tests = [({"product": "Latte"}, {"content": [{"type": "text", "text": "latte: $3.80"}]}),
             ({"product": "mocha"}, {"content": [{"type": "text", "text": f"No product called 'mocha'. Products: {', '.join(PRICES)}"}],
                                     "is_error": True})]
    for args, want in tests:
        try:
            got = await get_price.handler(args)
        except Exception as e:
            print(f"[FAIL] TODO 1: get_price {args} crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 1: get_price {args} should return {want}\n       got {got}")
            return
    print("[PASS] TODO 1: get_price answers, and an unknown product is an error result that lists the products")

    schema = place_order.input_schema
    if not isinstance(schema, dict) or schema.get("properties", {}).get("quantity", {}).get("minimum") != 1:
        print("[FAIL] TODO 2: place_order needs the full JSON Schema with quantity {type: integer, minimum: 1}")
        return
    ORDERS.clear()
    tests = [({"product": "latte", "quantity": 2}, {"content": [{"type": "text", "text": "Order #1001: 2 x latte = $7.60"}]}),
             ({"product": "latte", "quantity": 0}, {"content": [{"type": "text", "text": "quantity must be a whole number of at least 1"}],
                                                    "is_error": True}),
             ({"product": "latte", "quantity": 1.5}, {"content": [{"type": "text", "text": "quantity must be a whole number of at least 1"}],
                                                      "is_error": True}),
             ({"product": "pizza", "quantity": 1}, {"content": [{"type": "text", "text": f"No product called 'pizza'. Products: {', '.join(PRICES)}"}],
                                                    "is_error": True})]
    for args, want in tests:
        try:
            got = await place_order.handler(args)
        except Exception as e:
            print(f"[FAIL] TODO 2: place_order {args} crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 2: place_order {args} should return {want}\n       got {got}")
            return
    if ORDERS != [("latte", 2)]:
        print(f"[FAIL] TODO 2: only the valid order should be in ORDERS, got {ORDERS}")
        return
    print("[PASS] TODO 2: place_order checks the product and quantity, and records valid orders")

    if not isinstance(SHOP, dict) or SHOP.get("type") != "sdk" or SHOP.get("name") != "shop":
        print("[FAIL] TODO 3: SHOP = create_sdk_mcp_server(name=\"shop\", version=\"1.0.0\", tools=[get_price, place_order])")
        return
    print("[PASS] TODO 3: the shop MCP server")

    try:
        options = make_options()
    except Exception as e:
        print(f"[FAIL] TODO 4 crashed: {type(e).__name__}: {e}")
        return
    if not isinstance(options, ClaudeAgentOptions) or options.tools != [] or options.mcp_servers != {"shop": SHOP} \
            or sorted(options.allowed_tools) != ["mcp__shop__get_price", "mcp__shop__place_order"] or options.max_turns != 6:
        print("[FAIL] TODO 4: check tools=[], mcp_servers={'shop': SHOP}, allowed_tools (mcp__shop__...) and max_turns=6")
        return
    ORDERS.clear()
    messages = await collect("What's the price of a latte and an espresso?", options, PretendClaudeCode(options))
    s = summarize(messages)
    if s["tools_used"] != ["mcp__shop__get_price", "mcp__shop__get_price"] or "3.80" not in (s["answer"] or ""):
        print(f"[FAIL] TODO 4: asking two prices should call mcp__shop__get_price twice; got {s['tools_used']}, {s['answer']!r}")
        return
    print(f"[PASS] TODO 4: Claude Code found your tools: {s['tools_used']}")
    messages = await collect("Order 3 croissants", options, PretendClaudeCode(options))
    if ORDERS != [("croissant", 3)]:
        print(f"[FAIL] TODO 4: 'Order 3 croissants' should place one order, ORDERS is {ORDERS}")
        return
    print(f"[PASS] an order went all the way through: {summarize(messages)['answer']}")
    print("\nModule 2 complete! Chat for free:  .\\.venv\\Scripts\\python module2_custom_tools\\exercise.py fake")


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
