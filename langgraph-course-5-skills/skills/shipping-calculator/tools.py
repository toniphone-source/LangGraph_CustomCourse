"""Tools that come with the shipping-calculator skill.

A skill's tools.py has two parts:
  TOOLS: the descriptions Claude reads (same format as Course 2)
  one Python function per tool, with the same name
"""

TOOLS = [
    {
        "name": "calculate_shipping",
        "description": "Shipping price and delivery time for an order.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_total": {"type": "number", "description": "Order total in USD"},
                "express": {"type": "boolean", "description": "True for express shipping"},
            },
            "required": ["order_total"],
        },
    },
]


def calculate_shipping(order_total, express=False):
    if express:
        return "Express: $12.50, arrives in 1 to 2 business days."
    if order_total > 40:
        return "Standard: free (order over $40), arrives in 3 to 5 business days."
    return "Standard: $4.90, arrives in 3 to 5 business days."
