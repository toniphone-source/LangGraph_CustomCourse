"""
SOLUTION: Module 0, Python warm-up
"""
from typing import TypedDict


class Order(TypedDict):
    item: str
    price: float
    total: float


def add_tax(order: Order) -> dict:
    return {"total": order["price"] * 1.19}


def merge(state: dict, update: dict) -> dict:
    return {**state, **update}


# ---------------------------------------------------------------------------
# Self-check: don't edit below this line. Run the file to test your work.
# ---------------------------------------------------------------------------
def check():
    passed = True

    keys = getattr(Order, "__annotations__", {})
    if set(keys) == {"item", "price", "total"}:
        print("[PASS] TODO 1: Order has item, price and total")
    else:
        print(f"[FAIL] TODO 1: Order should have keys item, price, total. Found: {list(keys)}")
        passed = False

    order = {"item": "coffee", "price": 100.0, "total": 0.0}
    result = add_tax(order)
    if isinstance(result, dict) and round(result.get("total", 0), 2) == 119.0 and len(result) == 1:
        print("[PASS] TODO 2: add_tax returns only {'total': 119.0}")
    else:
        print(f"[FAIL] TODO 2: add_tax should return {{'total': 119.0}}, got: {result}")
        passed = False

    merged = merge(order, {"total": 119.0})
    if merged == {"item": "coffee", "price": 100.0, "total": 119.0}:
        print("[PASS] TODO 3: merge combines state and update")
    else:
        print(f"[FAIL] TODO 3: expected {{'item': 'coffee', 'price': 100.0, 'total': 119.0}}, got: {merged}")
        passed = False

    print("\nModule 0 complete! On to Module 1." if passed else "\nKeep going: fix the [FAIL] lines above.")


if __name__ == "__main__":
    check()
