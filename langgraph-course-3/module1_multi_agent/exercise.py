"""
Module 1: Multi-agent graphs
                          +--> shop        (a whole agent: agent <-> tools, as a SUBGRAPH)  --+
    START --> router -----+--> translator  (one Claude call)                                --+--> END
                          +--> general     (one Claude call)                                --+

Self-check (free, fake Claude):    .venv/Scripts/python module1_multi_agent/exercise.py
Chat with a free pretend team:     .venv/Scripts/python module1_multi_agent/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python module1_multi_agent/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course_helpers.py
import operator
from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from course_helpers import call_claude, text_of, build_shop_agent, last_text

client = None  # filled in at the bottom: a fake, pretend or real Claude
# -----------------------------------------------------------------------------

ROUTER_SYSTEM = ("You are a router. Decide which specialist should handle the user's message: "
                 "'shop' (prices, products, orders), 'translator' (translating text) or "
                 "'general' (anything else). Answer with exactly one word: shop, translator or general.")
TRANSLATOR_SYSTEM = "You are a translator. Translate the user's text to Spanish. Reply with the translation only."
GENERAL_SYSTEM = "You are a friendly general assistant. Keep answers short."

SPECIALISTS = ["shop", "translator", "general"]

# The shop specialist: your whole Course 2 shop agent, compiled as its own graph (done for you).
# `lambda: client` = a tiny function that returns whatever `client` is right now.
SHOP_AGENT = build_shop_agent(lambda: client)


class State(TypedDict):
    messages: Annotated[list, operator.add]   # the conversation (grows)
    specialist: str                           # set by the router


# TODO 1: router
#   1. question = the LATEST message's content (the user's plain text)
#   2. ask Claude with ONLY that one user message, and system=ROUTER_SYSTEM
#   3. choice = text_of(response).strip().lower()
#   4. safety net: if choice is not in SPECIALISTS, use "general"
#   5. return {"specialist": choice}
#   HINT: the latest message is state["messages"][-1], its text is ["content"]
def router(state: State) -> dict:
    question =state["messages"][-1]["content"]
    response = call_claude(client, [{"role": "user", "content": question}], system=ROUTER_SYSTEM)
    choice = text_of(response).strip().lower()
    if choice not in SPECIALISTS:
        choice = "general"
    return {"specialist": choice}


# TODO 2: route_to_specialist (a router FUNCTION for the conditional edge, like Course 1)
#   Return the node name stored in state["specialist"].
#   The Literal[...] return type is already there so the Mermaid drawing is correct.
def route_to_specialist(state: State) -> Literal["shop", "translator", "general"]:
    specialist = state["specialist"]
    return specialist

# TODO 3: shop (runs the SUBGRAPH)
#   1. result = SHOP_AGENT.invoke({"messages": state["messages"]})
#   2. keep only the NEW messages:  result["messages"][len(state["messages"]):]
#   3. return {"messages": <the new messages>}
#   HINT: returning the whole result["messages"] would DUPLICATE the conversation (see LESSON.md)
def shop(state: State) -> dict:
    result = SHOP_AGENT.invoke({"messages": state["messages"]})
    new_message = result["messages"][len(state["messages"]):]
    return {"messages": new_message}

# TODO 4: translator and general: each is ONE Claude call
#   - send ONLY the latest user message (like the router), with its own system prompt
#   - return ONE assistant message, exactly like Course 2's chatbot:
#       {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}
def translator(state: State) -> dict:
    question =state["messages"][-1]["content"]
    response = call_claude(client, [{"role": "user", "content": question}], system=TRANSLATOR_SYSTEM)
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


def general(state: State) -> dict:
    question = state["messages"][-1]["content"]
    response = call_claude(client, [{"role": "user", "content": question}], system=GENERAL_SYSTEM)
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}

# TODO 5: build the team
#   - nodes: "router", "shop", "translator", "general"
#   - START -> router
#   - conditional edge from router using route_to_specialist
#   - every specialist -> END
#   - compile WITH a checkpointer (so the conversation is remembered)
def build_graph():
    builder = StateGraph(State)
    builder.add_node("router", router)
    builder.add_node("shop", shop)
    builder.add_node("translator", translator)
    builder.add_node("general", general)
    builder.add_edge(START, "router")
    builder.add_conditional_edges("router", route_to_specialist)
    builder.add_edge("shop", END)
    builder.add_edge("translator", END)
    builder.add_edge("general", END)
    return builder.compile(checkpointer=InMemorySaver())


# Done for you: send one message, return (which specialist answered, its text)
def ask(graph, thread: str, text: str):
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    return result["specialist"], last_text(result)


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        print("       Hint: TODO 5 (nodes and edges)")
        return
    if graph.checkpointer is None:
        print("[FAIL] TODO 5: compile WITH a checkpointer: builder.compile(checkpointer=InMemorySaver())")
        return

    def run(thread, text, script):
        global client
        fake = FakeClaude(script)
        client = fake
        config = {"configurable": {"thread_id": thread}}
        path = node_path(graph, {"messages": [{"role": "user", "content": text}]}, config)
        return path, graph.get_state(config).values, fake

    ok = True
    # Test 1: a shop question goes to the shop SUBGRAPH, which loops through a tool
    try:
        path, state, fake = run("t1", "How much is a coffee?", [
            fake_text("shop"),
            fake_tool_calls(("toolu_1", "get_price", {"product": "coffee"})),
            fake_text("A coffee costs $4.50."),
        ])
    except Exception as e:
        print(f"[FAIL] A shop question crashed: {type(e).__name__}: {e}")
        return
    first = fake.requests[0] if fake.requests else {}
    if first.get("system") == ROUTER_SYSTEM and first.get("messages") == [{"role": "user", "content": "How much is a coffee?"}]:
        print("[PASS] router asked Claude with ROUTER_SYSTEM and only the latest message")
    else:
        print(f"[FAIL] router should send only the latest message with ROUTER_SYSTEM. Sent: {first}")
        print("       Hint: TODO 1")
        return
    if path == ["router", "shop"] and state.get("specialist") == "shop":
        print("[PASS] 'How much is a coffee?' -> router -> shop")
    else:
        print(f"[FAIL] expected path router -> shop, got {' -> '.join(path) or '(nothing)'} "
              f"(specialist={state.get('specialist')!r})")
        print("       Hint: TODO 2 (return state['specialist']) and TODO 5 (the conditional edge)")
        return
    roles = [m["role"] for m in state.get("messages", [])]
    if roles == ["user", "assistant", "user", "assistant"] and last_text(state) == "A coffee costs $4.50.":
        print("[PASS] the shop subgraph ran its tool loop and its messages were added once")
    else:
        print(f"[FAIL] after the shop subgraph the conversation should be user, assistant, user, assistant")
        print(f"       got roles {roles}")
        if roles.count("user") > 2:
            print("       Messages were DUPLICATED: return only result['messages'][len(state['messages']):]")
        ok = False

    # Test 2: a translation goes to the translator
    try:
        path, state, fake = run("t2", "Translate good morning to Spanish", [
            fake_text("translator"), fake_text("Buenos días"),
        ])
    except Exception as e:
        print(f"[FAIL] A translation crashed: {type(e).__name__}: {e}")
        return
    req = fake.requests[1] if len(fake.requests) > 1 else {}
    if (path == ["router", "translator"] and req.get("system") == TRANSLATOR_SYSTEM
            and req.get("messages") == [{"role": "user", "content": "Translate good morning to Spanish"}]
            and last_text(state) == "Buenos días"):
        print("[PASS] 'Translate ...' -> router -> translator (with TRANSLATOR_SYSTEM)")
    else:
        print(f"[FAIL] translator: path {path}, sent {req.get('messages')} with system {req.get('system')!r}")
        print("       Hint: TODO 4 (send only the latest user message, with TRANSLATOR_SYSTEM)")
        ok = False

    # Test 3: the safety net
    try:
        path, state, fake = run("t3", "What's a good name for a cat?", [
            fake_text("Hmm, I'd say this is a GENERAL question!"), fake_text("How about Whiskers?"),
        ])
    except Exception as e:
        print(f"[FAIL] An unexpected router answer crashed the graph: {type(e).__name__}: {e}")
        print("       Hint: the safety net in TODO 1 (if choice not in SPECIALISTS: choice = 'general')")
        return
    sent = fake.requests[1].get("messages") if len(fake.requests) > 1 else None
    if path == ["router", "general"] and last_text(state) == "How about Whiskers?" \
            and fake.requests[1].get("system") == GENERAL_SYSTEM \
            and sent == [{"role": "user", "content": "What's a good name for a cat?"}]:
        print("[PASS] an unexpected router answer safely falls back to general")
    else:
        print(f"[FAIL] safety net: expected router -> general, got {path}")
        print(f"       general should send [{{'role': 'user', 'content': <the question>}}] with GENERAL_SYSTEM; sent {sent}")
        ok = False

    # Test 4: memory: the shop subgraph sees the whole conversation of its thread
    try:
        path, state, fake = run("t1", "And how much is a tea?", [
            fake_text("shop"), fake_text("Tea is $3.00."),
        ])
    except Exception as e:
        print(f"[FAIL] Second shop question crashed: {type(e).__name__}: {e}")
        return
    sent = fake.requests[1].get("messages", []) if len(fake.requests) > 1 else []
    if len(sent) == 5:
        print("[PASS] the shop subgraph received the whole conversation (memory works)")
    else:
        print(f"[FAIL] on the second question the shop subgraph should get 5 messages, got {len(sent)}")
        print("       Hint: pass state['messages'] (all of them) to SHOP_AGENT.invoke")
        ok = False

    if ok:
        print("\nModule 1 self-check complete! Chat with your team for free:")
        print("  .\\.venv\\Scripts\\python module1_multi_agent\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PRICES, PretendTeamClaude, real_client
    if pretend:
        client = PretendTeamClaude(PRICES)
        print("Using the PRETEND team: free and rule-based. It only understands simple sentences.")
    else:
        client = real_client()
    graph = build_graph()
    print("Talk to the team (shop, translator, general). Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        specialist, reply = ask(graph, "live-team", text)
        print(f"[router -> {specialist}]  {reply}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
