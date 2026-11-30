# Module 2: A web UI for your agent (25 min)

## From the terminal to the browser

So far you've talked to your agents with `input()` in a terminal. Real apps have a **web page**.
In this module your shop agent (with order approval, from Course 2) gets one:

```
 ┌──────────── Browser (chat.html, done for you) ───────────┐
 │  You: order 2 coffees                                    │
 │  ⏸ Claude wants to order 2 x coffee. Approve?            │
 │     [Approve] [Decline]                                  │
 └──────────────────────────┬───────────────────────────────┘
                            │  POST /chat  {"message": "order 2 coffees", "thread": "abc"}
                            ▼
 ┌──────────── Your Python server (Flask) ──────────────────┐
 │  @app.route("/chat")  →  GRAPH.invoke(...)  →  JSON back │
 └──────────────────────────────────────────────────────────┘
```

The page is **done for you** ([chat.html](chat.html)). Your job is the **server**: the Python
side that receives messages from the page, runs the graph, and sends answers back.

## Flask in 3 ideas

[Flask](https://flask.palletsprojects.com) is a small, popular Python library for web servers.

### 1. An app, and routes

```python
from flask import Flask
app = Flask(__name__)

@app.route("/")
def home():
    return "Hello from Python!"
```

`@app.route("/")` is a **decorator**: the line right above a function that says *"when the browser
asks for this address, run this function and send back what it returns."* Run the server, open
`http://127.0.0.1:5000/` in Chrome, and you'll see *Hello from Python!*.

### 2. Receiving and sending JSON

The page and the server talk in **JSON**, which looks just like Python dicts:

```python
from flask import jsonify, request

@app.route("/echo", methods=["POST"])          # POST = the page is SENDING data
def echo():
    data = request.get_json()                  # what the page sent, as a dict
    return jsonify({"you_said": data["message"]})   # a dict, sent back as JSON
```

### 3. The server keeps running

`app.run()` starts a server that **waits for requests forever**, until you press **Ctrl+C** in
the terminal. Each message from the page is one call to one of your route functions.

## The two routes your page needs

| Route | The page sends | Your function does | It sends back |
|---|---|---|---|
| `POST /chat` | `{"message": "...", "thread": "..."}` | `GRAPH.invoke(user message, config)` | `{"reply": "..."}` or `{"question": "..."}` |
| `POST /approve` | `{"answer": "yes" or "no", "thread": "..."}` | `GRAPH.invoke(Command(resume=answer), config)` | same as above |

Both routes end the same way, so put that in one helper, `to_json(result)`:

- if the graph **paused** (`"__interrupt__" in result`) → `{"question": <the question>}`; the page
  shows **Approve / Decline** buttons,
- otherwise → `{"reply": <Claude's final text>}`; the page shows a chat bubble.

That's the `while "__interrupt__"` loop from Course 2, split across two web requests: the
**person's click** is what triggers the next `/approve`.

## `thread`: one conversation per browser tab

The page makes up a random `thread` id when it loads and sends it with every request. Your server
uses it as the `thread_id`, exactly like before. Open two tabs and you have two separate
conversations. Reload the page and you start fresh.

---

## ✏️ Your task

Write the server in [exercise.py](exercise.py): the `to_json` helper and the `/chat` and
`/approve` routes. The `/` route (serving the page) is done for you as an example.

```powershell
.\.venv\Scripts\python module2_web_ui\exercise.py          # self-check (free, no server needed)
.\.venv\Scripts\python module2_web_ui\exercise.py fake     # start the server with a free pretend Claude
.\.venv\Scripts\python module2_web_ui\exercise.py live     # start it with the real Claude (needs a key)
```

With `fake` or `live`, open **http://127.0.0.1:5000** in Chrome and chat. Try
*"How much do 3 coffees cost?"*, then *"order 2 coffees"* and click **Approve**. Stop the server
with **Ctrl+C** in the terminal.

**Bonus 2a:** add a `GET /orders` route that returns `{"orders": ORDERS}`, and open
`http://127.0.0.1:5000/orders` in Chrome after placing an order.

**Bonus 2b (bigger):** put your **Module 1 agent team** behind the web page instead of the shop
agent. Change the page's title and description in `chat.html` to match.

### Bonus 2b, step by step

**1. Import your Module 1 file** at the top of `exercise.py`, right after `app = Flask(__name__)`:

```python
import module1_multi_agent.exercise as team     # your Module 1 file
TEAM = team.build_graph()
USE_TEAM = False                                # the "team" run mode switches this on
```

This works because the setup line at the top of the file puts the course folder on Python's
search path, so `module1_multi_agent` can be found like any other package. Importing a file runs
its top level (the setup, the definitions, `SHOP_AGENT = ...`), but **not** the code under
`if __name__ == "__main__":`, so Module 1's self-check doesn't start.

**2. Share the client.** Every Python file has its own global variables. Module 1's nodes use
*Module 1's* `client`, which is still `None`, so give it this file's client before each run:

```python
def current_graph():
    if USE_TEAM:
        team.client = client          # "the client variable inside the team module"
        return TEAM
    return GRAPH
```

**3. Use it in both routes:** replace `GRAPH.invoke(` with `current_graph().invoke(` in `/chat`
and `/approve`.

**4. Run it:**

```powershell
.\.venv\Scripts\python module2_web_ui\exercise.py              # self-check: still uses the shop agent
.\.venv\Scripts\python module2_web_ui\exercise.py team fake    # serve your TEAM, free pretend Claude
```

Open http://127.0.0.1:5000 and ask a price, a translation and something else: the router picks a
different specialist each time. The team never pauses for approval (its shop agent has no
`place_order`), so `/approve` isn't used in team mode.
