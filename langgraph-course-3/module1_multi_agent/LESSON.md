# Module 1: Multi-agent graphs (25 min)

## One agent can't be good at everything

Your shop agent is great at prices. But what if a customer asks *"translate 'thank you' to
Spanish"* or *"what's a good name for a cat?"* You could keep adding tools and instructions to
one agent until it's a confused mess, or you can build a **team**:

```
                         ┌──► [ shop ]        a whole agent: agent ⇄ tools (Course 2!)
START ──► [ router ] ────┼──► [ translator ]  one Claude call with a translator prompt
                         └──► [ general ]     one Claude call with a general prompt
                                    │
                                    ▼
                                   END
```

- The **router agent** reads the message and decides *who* should handle it. That's Course 1's
  support-ticket router, except Claude makes the decision instead of `if "refund" in text`.
- Each **specialist agent** has its own instructions (and maybe its own tools) and is good at one job.

This pattern is called a **router**, or **supervisor**, multi-agent system.

## The router: Claude answers with one word

The router doesn't chat. It asks Claude to **classify** the message:

```python
ROUTER_SYSTEM = ("You are a router. Decide which specialist should handle the user's message: "
                 "'shop', 'translator' or 'general'. Answer with exactly one word.")

response = call_claude(client, [{"role": "user", "content": question}], system=ROUTER_SYSTEM)
choice = text_of(response).strip().lower()     # "shop"
```

> **Safety net:** an AI doesn't always follow instructions perfectly. It might answer
> `"Shop."` or `"I'd say shop"`. Always check the answer is one you expect, and fall back to a
> safe default if it isn't. Never let an unexpected AI answer crash your graph.

```python
if choice not in ["shop", "translator", "general"]:
    choice = "general"
```

The router saves its choice in the state (`{"specialist": choice}`), and a normal conditional
edge (Course 1!) sends the graph to that node.

## Subgraphs: a whole graph as one step

The shop specialist isn't a single Claude call. It's the **whole agent loop** you built in
Course 2 (`agent ⇄ tools`). In LangGraph, a compiled graph can be used **inside another graph**.
Then it's called a **subgraph**.

The clearest way: **call the subgraph inside a normal node**:

```python
SHOP_AGENT = build_shop_agent(lambda: client)      # a compiled graph (done for you)

def shop(state):
    result = SHOP_AGENT.invoke({"messages": state["messages"]})       # run the whole sub-agent
    new_messages = result["messages"][len(state["messages"]):]        # keep only what it ADDED
    return {"messages": new_messages}
```

To the main graph, `shop` is one ordinary node. Inside, the sub-agent may loop through its tools
several times.

### Why "keep only what it added"?

`SHOP_AGENT` returns the **whole** conversation: the messages you gave it *plus* its new ones.
Your main graph's `messages` uses the `operator.add` reducer, which **adds** whatever a node
returns. Returning the whole list would add every old message a second time.

```python
state["messages"]                                  # [user]
result["messages"]                                 # [user, assistant, user(tool result), assistant]
result["messages"][len(state["messages"]):]        #       [assistant, user(tool result), assistant]
```

`my_list[3:]` is a **slice**: "everything from position 3 to the end". Here the slice starts
right after the old messages, so you keep only the new ones.

> LangGraph also lets you write `builder.add_node("shop", SHOP_AGENT)` directly. It's shorter,
> but with an `operator.add` list it **duplicates** the conversation for exactly the reason above.
> Calling the subgraph inside a node keeps you in control.

## `lambda: client`, what's that?

`build_shop_agent(lambda: client)` gives the shop agent a tiny function that returns
**whatever `client` is right now**. `lambda: client` is short for:

```python
def get_client():
    return client
```

That way the sub-agent uses the same fake, pretend or real Claude as the rest of the exercise.

## Watching the team work

`stream` (Course 1, Module 2) shows which specialist took the job:

```python
for step in graph.stream(user_input, config, stream_mode="updates"):
    print(list(step))
# ['router']
# ['shop']
```

---

## ✏️ Your task

Build the team in [exercise.py](exercise.py): a router plus three specialists (the shop agent is
a subgraph).

```powershell
.\.venv\Scripts\python module1_multi_agent\exercise.py          # self-check (free)
.\.venv\Scripts\python module1_multi_agent\exercise.py fake     # chat with a free pretend team
.\.venv\Scripts\python module1_multi_agent\exercise.py live     # real Claude (needs an API key)
```

In fake mode, try: *"How much do 3 coffees cost?"*, *"Translate good morning to Spanish"*,
*"What's a good name for a cat?"*. Each reply shows which specialist answered.

**Bonus 1:** add a fourth specialist, `"poet"`, that answers everything as a short poem. You'll
need to update the router's prompt, `SPECIALISTS`, a node, and an edge.
