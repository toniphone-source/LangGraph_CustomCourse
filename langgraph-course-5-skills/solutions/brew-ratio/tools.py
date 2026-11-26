"""SOLUTION: the tools of the brew-ratio skill."""

TOOLS = [
    {
        "name": "brew_ratio",
        "description": "Grams of coffee to use for a brewing method and an amount of water.",
        "input_schema": {
            "type": "object",
            "properties": {
                "method": {"type": "string", "enum": ["espresso", "filter", "french press"]},
                "water_ml": {"type": "number", "description": "Amount of water in ml"},
            },
            "required": ["method", "water_ml"],
        },
    },
]

RATIOS = {"espresso": 2, "filter": 16, "french press": 15}   # grams of water per gram of coffee


def brew_ratio(method, water_ml):
    if method not in RATIOS:
        return f"Unknown method {method!r}. Choose espresso, filter or french press."
    grams = round(water_ml / RATIOS[method], 1)
    return f"{grams:g} g of coffee for {water_ml:g} ml of water ({method}, ratio 1:{RATIOS[method]})"
