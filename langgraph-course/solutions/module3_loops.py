"""
SOLUTION: Module 3, loops
"""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    secret: int
    low: int
    high: int
    max_attempts: int
    attempts: int
    guess: int
    result: str


def guess(state: State) -> dict:
    low = state["low"]
    high = state["high"]
    middle = (low + high) // 2

    if middle < state["secret"]:
        low = middle + 1
    elif middle > state["secret"]:
        high = middle - 1

    return {"guess": middle, "attempts": state["attempts"] + 1, "low": low, "high": high}


def celebrate(state: State) -> dict:
    return {"result": f"Found {state['secret']} in {state['attempts']} attempts"}


def give_up(state: State) -> dict:
    return {"result": f"Gave up after {state['attempts']} attempts"}


def route(state: State) -> str:
    # "Found it" must be checked FIRST: if the last allowed guess is correct, we won!
    if state["guess"] == state["secret"]:
        return "celebrate"
    if state["attempts"] >= state["max_attempts"]:
        return "give_up"
    return "guess"


def build_graph():
    builder = StateGraph(State)

    builder.add_node("guess", guess)
    builder.add_node("celebrate", celebrate)
    builder.add_node("give_up", give_up)

    builder.add_edge(START, "guess")
    builder.add_conditional_edges("guess", route)
    builder.add_edge("celebrate", END)
    builder.add_edge("give_up", END)

    return builder.compile()


# ---------------------------------------------------------------------------
# Self-check: don't edit below this line. Run the file to test your work.
# ---------------------------------------------------------------------------
TESTS = [
    # secret, max_attempts, expected result
    (37, 10, "Found 37 in 3 attempts"),
    (100, 10, "Found 100 in 7 attempts"),
    (1, 10, "Found 1 in 6 attempts"),
    (50, 1, "Found 50 in 1 attempts"),
    (100, 3, "Gave up after 3 attempts"),
]


def check():
    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        print("       Hint: check TODO 4")
        return

    all_ok = True
    for secret, max_attempts, expected in TESTS:
        start = {"secret": secret, "low": 1, "high": 100, "max_attempts": max_attempts, "attempts": 0}
        try:
            result = graph.invoke(start, {"recursion_limit": 30})
        except Exception as e:
            all_ok = False
            print(f"[FAIL] secret={secret}, max_attempts={max_attempts}: {type(e).__name__}")
            if "Recursion limit" in str(e):
                print("       The loop never stopped! Check your router (TODO 3) and that guess()")
                print("       updates attempts, low and high (TODO 1).")
            else:
                print(f"       {e}")
            continue

        if result.get("result") == expected:
            print(f"[PASS] secret={secret:3}, max_attempts={max_attempts:2} -> {expected}")
        else:
            all_ok = False
            print(f"[FAIL] secret={secret}, max_attempts={max_attempts}")
            print(f"       expected: {expected!r}")
            print(f"       got:      {result.get('result')!r}  (full state: {result})")

    if all_ok:
        print("\nModule 3 complete! Your graph can loop and knows when to stop.")
        print("Bonus 3: add a history field that records every guess.")


if __name__ == "__main__":
    check()
