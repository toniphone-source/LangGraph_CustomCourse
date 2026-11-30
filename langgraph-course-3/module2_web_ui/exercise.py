"""
Module 2: A web UI for your agent
The browser page (chat.html) is done for you. You write the Python SERVER that connects it to the graph.

Self-check (free, no server):        .venv/Scripts/python module2_web_ui/exercise.py
Server with a free pretend Claude:   .venv/Scripts/python module2_web_ui/exercise.py fake
Server with the real Claude:         .venv/Scripts/python module2_web_ui/exercise.py live
Then open http://127.0.0.1:5000 in Chrome. Stop the server with Ctrl+C.
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course_helpers.py
from flask import Flask, jsonify, request, send_file
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from course_helpers import build_shop_agent, last_text
import module1_multi_agent.exercise as team     # your Module 1 file
TEAM = team.build_graph()
USE_TEAM = False    




client = None  # filled in at the bottom: a fake, pretend or real Claude

# The shop agent WITH order approval (your Course 2 Module 4), with memory for every thread
GRAPH = build_shop_agent(lambda: client, with_orders=True, checkpointer=InMemorySaver())
PAGE = pathlib.Path(__file__).with_name("chat.html")

app = Flask(__name__)
# -----------------------------------------------------------------------------

def current_graph():
    if USE_TEAM:
        team.client = client          # set the client variable INSIDE the team module
        return TEAM
    return GRAPH


# Done for you, as an example: when the browser opens "/", send it the chat page.
@app.route("/")
def home():
    return send_file(PAGE)


# TODO 1: to_json(result) -> dict
#   Turn a graph result into the answer for the page:
#   - if the graph paused:  "__interrupt__" in result  ->  {"question": result["__interrupt__"][0].value}
#   - otherwise                                        ->  {"reply": last_text(result)}
def to_json(result) -> dict:
    if "__interrupt__" in result:
        return {"question": result["__interrupt__"][0].value}
    return {"reply": last_text(result)}


# TODO 2: the /chat route
#   1. put the decorator above the function:   @app.route("/chat", methods=["POST"])
#   2. data = request.get_json()      ->  {"message": "...", "thread": "..."}
#   3. config = {"configurable": {"thread_id": data["thread"]}}
#   4. result = GRAPH.invoke({"messages": [ <one user message with data["message"]> ]}, config)
#   5. return jsonify(to_json(result))
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    config = {"configurable": {"thread_id": data["thread"]}}
    result = current_graph().invoke({"messages": [{"role": "user", "content": data["message"]}]}, config)
    return jsonify(to_json(result))

# TODO 3: the /approve route (the person clicked Approve or Decline)
#   1. decorator:  @app.route("/approve", methods=["POST"])
#   2. data = request.get_json()      ->  {"answer": "yes" or "no", "thread": "..."}
#   3. resume the paused graph:  GRAPH.invoke(Command(resume=data["answer"]), config)
#   4. return jsonify(to_json(result))
#   HINT: same config as /chat (same thread), so LangGraph finds the paused conversation
@app.route("/approve", methods=["POST"])
def approve():
    data = request.get_json()
    config = {"configurable": {"thread_id": data["thread"]}}
    result = current_graph().invoke(Command(resume=data["answer"]), config)
    return jsonify(to_json(result))

@app.route("/orders")          # Bonus 2a
def orders():
    from course_helpers import ORDERS
    return jsonify({"orders": ORDERS})


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import ORDERS, FakeClaude, fake_text, fake_tool_calls

    web = app.test_client()   # a pretend browser: sends requests to your routes without a real server
    routes = {rule.rule for rule in app.url_map.iter_rules()}

    page = web.get("/")
    if page.status_code == 200 and b"<title>" in page.data:
        print("[PASS] GET / serves the chat page")
    else:
        print(f"[FAIL] GET / should return the page, got status {page.status_code}")
        return
    for route, todo in (("/chat", "TODO 2"), ("/approve", "TODO 3")):
        if route not in routes:
            print(f"[FAIL] {todo}: there is no {route} route yet. Add  @app.route(\"{route}\", methods=[\"POST\"])")
            print("       on the line right above the function.")
            return

    def post(url, body, script=None):
        global client
        if script is not None:
            client = FakeClaude(script)
        response = web.post(url, json=body)
        if response.status_code != 200:
            raise RuntimeError(f"{url} answered with status {response.status_code} (a Python error in your route)")
        return response.get_json()

    ok = True
    ORDERS.clear()
    # Test 1: a normal question gets a reply
    try:
        answer = post("/chat", {"message": "Price of tea?", "thread": "w1"}, [
            fake_tool_calls(("toolu_1", "get_price", {"product": "tea"})), fake_text("Tea is $3.00."),
        ])
    except Exception as e:
        print(f"[FAIL] POST /chat crashed: {e}")
        print("       Run the self-check again and read the Python error printed above it.")
        return
    if answer == {"reply": "Tea is $3.00."}:
        print("[PASS] POST /chat -> {'reply': 'Tea is $3.00.'}")
    else:
        print(f"[FAIL] POST /chat should answer {{'reply': 'Tea is $3.00.'}}, got {answer}")
        print("       Hint: TODO 1 (to_json) and step 5 of TODO 2 (return jsonify(...))")
        return

    # Test 2: an order pauses for approval, then Approve places it
    try:
        answer = post("/chat", {"message": "order 2 coffees", "thread": "w2"}, [
            fake_tool_calls(("toolu_2", "place_order", {"product": "coffee", "quantity": 2})),
            fake_text("Done! 2 coffees ordered."),
        ])
        if "2 x coffee" in str(answer.get("question", "")):
            print(f"[PASS] An order pauses and asks: {answer['question']!r}")
        else:
            print(f"[FAIL] 'order 2 coffees' should answer with a question, got {answer}")
            print("       Hint: TODO 1: check  \"__interrupt__\" in result  first")
            return
        answer = post("/approve", {"answer": "yes", "thread": "w2"})
    except Exception as e:
        print(f"[FAIL] The order/approve flow crashed: {e}")
        return
    if answer == {"reply": "Done! 2 coffees ordered."} and ORDERS == [("coffee", 2)]:
        print("[PASS] POST /approve 'yes' -> the order was placed and Claude replied")
    else:
        print(f"[FAIL] after approving, expected reply 'Done! 2 coffees ordered.' and ORDERS [('coffee', 2)]")
        print(f"       got {answer} and ORDERS {ORDERS}")
        print("       Hint: TODO 3 must resume with Command(resume=data['answer']) on the SAME thread")
        ok = False

    # Test 3: Decline places nothing
    try:
        post("/chat", {"message": "order a cake", "thread": "w3"}, [
            fake_tool_calls(("toolu_3", "place_order", {"product": "cake", "quantity": 1})),
            fake_text("OK, no cake then."),
        ])
        answer = post("/approve", {"answer": "no", "thread": "w3"})
    except Exception as e:
        print(f"[FAIL] Declining crashed: {e}")
        return
    if answer == {"reply": "OK, no cake then."} and ORDERS == [("coffee", 2)]:
        print("[PASS] POST /approve 'no' -> nothing was ordered")
    else:
        print(f"[FAIL] after declining: reply {answer}, ORDERS {ORDERS} (should still be [('coffee', 2)])")
        ok = False

    if ok:
        print("\nModule 2 self-check complete! Start your server with the free pretend Claude:")
        print("  .\\.venv\\Scripts\\python module2_web_ui\\exercise.py fake")
        print("then open http://127.0.0.1:5000 in Chrome.")


def serve(pretend=False, team_mode=False):
    global client, USE_TEAM
    from course_helpers import PRICES, PretendShopClaude, PretendTeamClaude, real_client
    if team_mode:   # Bonus 2b: your Module 1 team behind the page
        if "TEAM" not in globals():
            print("Bonus 2b: define TEAM at the top of this file first (see LESSON.md, 'Bonus 2b, step by step').")
            return
        USE_TEAM = True
    if pretend:
        client = PretendTeamClaude(PRICES) if team_mode else PretendShopClaude(PRICES)
        print("Using the PRETEND Claude: free and rule-based. It only understands simple sentences.")
    else:
        client = real_client()
    if team_mode:
        print("Serving your Module 1 agent TEAM (router + shop / translator / general).")
    print("\n  Open  http://127.0.0.1:5000  in Chrome.   Stop the server with Ctrl+C.\n")
    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    team_mode = "team" in sys.argv[1:]          # e.g.  exercise.py team fake   or   exercise.py team live
    if "live" in sys.argv[1:]:
        serve(team_mode=team_mode)
    elif "fake" in sys.argv[1:] or team_mode:
        serve(pretend=True, team_mode=team_mode)
    else:
        check()
