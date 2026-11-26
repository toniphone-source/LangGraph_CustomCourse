"""
Module 3: Loops
Build a number guessing robot:

              +----------+  not found yet, attempts left
              v          |
    START --> guess -----+--> celebrate --> END   (found it)
                         +--> give_up   --> END   (out of attempts)

Fill in every TODO, then run this file.
"""
from typing import Literal, TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    secret: int        # the number to find (input)
    low: int           # smallest number still possible (input: 1)
    high: int          # biggest number still possible (input: 100)
    max_attempts: int  # give up after this many guesses (input)
    attempts: int      # how many guesses so far (input: 0)
    guess: int         # the latest guess
    result: str        # final message
    history: str


# TODO 1: The guess node. It must:
#   1. pick the middle:            middle = (low + high) // 2     (// means whole-number division)
#   2. add 1 to attempts
#   3. if middle is too low  (middle < secret): the new low  is middle + 1
#      if middle is too high (middle > secret): the new high is middle - 1
#   4. return a dict with "guess", "attempts", "low" and "high"
#   Hint: start with  low = state["low"]  and  high = state["high"],
#         change them with if/elif, then return them.
def guess(state: State) -> dict:
    low = state["low"]
    high = state["high"]
    secret = state["secret"]
    middle = (low + high) // 2
    history = state.get("history", "")   # "" on the first guess, when history doesn't exist yet
    if (middle < secret):
        low = middle + 1
    if (middle > secret):
        high = middle - 1
    return {"attempts": state["attempts"] + 1, "guess": middle, "low": low, "high": high,
            "history": history + f"{middle}... "}


# TODO 2: The two exit nodes.
#   celebrate -> {"result": "Found <secret> in <attempts> attempts"}
#   give_up   -> {"result": "Gave up after <attempts> attempts"}
#   Example: "Found 37 in 3 attempts"
def celebrate(state: State) -> dict:
    secret  = state["secret"]
    attempts  = state["attempts"]
    print(f"       Guesses: {state['history']}")    # Bonus 3
    return {"result": f"Found {secret} in {attempts} attempts"}


def give_up(state: State) -> dict:
    attempts  = state["attempts"]
    print(f"       Guesses: {state['history']}")    # Bonus 3
    return {"result": f"Gave up after {attempts} attempts"}


# TODO 3: The router (your "while" condition). Return:
#   "celebrate" if the guess equals the secret
#   "give_up"   if attempts has reached max_attempts
#   "guess"     otherwise (loop back and try again)
#   Think: which check must come FIRST? (What if the last allowed guess is correct?)
def route(state: State) -> Literal["celebrate", "give_up", "guess"]:
    if state["guess"] == state["secret"]:
        return "celebrate"
    if state["attempts"] == state["max_attempts"]:
        return "give_up"
    else :
        return "guess"

def build_graph():
    builder = StateGraph(State)

    # TODO 4: Add the 3 nodes and the edges:
    #   - START -> guess
    #   - conditional edge from guess using route
    #   - celebrate -> END,  give_up -> END
    builder.add_node("guess", guess)
    builder.add_node("celebrate", celebrate)
    builder.add_node("give_up", give_up)
    builder.add_edge(START, "guess")
    builder.add_conditional_edges("guess", route)
    builder.add_edge("celebrate", END)
    builder.add_edge("give_up", END)
    graph = builder.compile()
    print("===== Copy everything below this line into https://mermaid.live =====")
    print(graph.get_graph().draw_mermaid())
    print("===== Copy everything above this line =====")
    return graph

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
