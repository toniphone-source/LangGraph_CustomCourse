"""Tools that come with the brew-ratio skill (you write them: see final_challenge/LESSON.md)."""

# TODO 1: describe the brew_ratio tool (same format as skills/shipping-calculator/tools.py)
#   inputs: "method" (string, one of "espresso", "filter", "french press") and "water_ml" (number), both required
#   EXAMPLE
#     (not a function, a list of descriptions) Once the skill is loaded, Claude calls it with a block like:
#         {"type": "tool_use", "id": "toolu_01", "name": "brew_ratio",
#          "input": {"method": "filter", "water_ml": 500}}
#     and the agent runs  brew_ratio(**block["input"])  =  brew_ratio(method="filter", water_ml=500)
TOOLS = []

RATIOS = {"espresso": 2, "filter": 16, "french press": 15}   # grams of water per gram of coffee


# TODO 2: brew_ratio(method, water_ml) -> str
#   - unknown method  -> "Unknown method 'x'. Choose espresso, filter or french press."
#   - otherwise grams = round(water_ml / RATIOS[method], 1) and return exactly:
#       f"{grams:g} g of coffee for {water_ml:g} ml of water ({method}, ratio 1:{RATIOS[method]})"
#   (:g prints 30.0 as 30 and 31.2 as 31.2)
#   EXAMPLE
#     brew_ratio("filter", 500)     -> "31.2 g of coffee for 500 ml of water (filter, ratio 1:16)"
#     brew_ratio("espresso", 60)    -> "30 g of coffee for 60 ml of water (espresso, ratio 1:2)"
#     brew_ratio("moka pot", 200)   -> "Unknown method 'moka pot'. Choose espresso, filter or french press."
def brew_ratio(method, water_ml):
    pass
