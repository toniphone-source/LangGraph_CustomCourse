"""
SOLUTION: Final challenge, a Claude-powered to-do assistant
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course_helpers.py
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command, interrupt
from course_helpers import call_claude

client = None  # filled in at the bottom: a fake Claude (self-check) or the real one (live)
# -----------------------------------------------------------------------------

SYSTEM_PROMPT = ("You are a to-do list assistant. Always use the tools to read or change the list; "
                 "never make up its contents. Keep replies short.")

TOOLS = [
    {"name": "add_todo", "description": "Add a task to the to-do list.",
     "input_schema": {"type": "object", "properties": {"task": {"type": "string"}}, "required": ["task"]}},
    {"name": "list_todos", "description": "Show the numbered to-do list.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "remove_todo", "description": "Remove a task by its number (1 = first). Needs user approval.",
     "input_schema": {"type": "object", "properties": {"number": {"type": "integer"}}, "required": ["number"]}},
]


class State(TypedDict):
    messages: Annotated[list, operator.add]
    todos: list[str]


def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM_PROMPT, tools=TOOLS)
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}


def route(state: State) -> str:
    if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]):
        return "tools"
    return END


def tools(state: State) -> dict:
    todos = list(state.get("todos", []))     # a COPY: safe when the node re-runs after an interrupt
    results = []
    for block in state["messages"][-1]["content"]:
        if block["type"] != "tool_use":
            continue
        result = {"type": "tool_result", "tool_use_id": block["id"]}
        name, args = block["name"], block["input"]

        if name == "add_todo":
            todos.append(args["task"])
            result["content"] = f"Added: {args['task']}"

        elif name == "list_todos":
            lines = [f"{i}. {todo}" for i, todo in enumerate(todos, start=1)]
            result["content"] = "\n".join(lines) if lines else "The list is empty."

        elif name == "remove_todo":
            number = args["number"]
            if not 1 <= number <= len(todos):                       # stretch goal a)
                result["content"], result["is_error"] = f"There is no to-do number {number}.", True
            else:
                task = todos[number - 1]
                answer = interrupt(f"Claude wants to remove #{number} '{task}'. Approve? (yes/no)")
                if answer.strip().lower() == "yes":
                    todos.pop(number - 1)
                    result["content"] = f"Removed: {task}"
                else:
                    result["content"], result["is_error"] = "The user declined. Nothing was removed.", True

        else:
            result["content"], result["is_error"] = f"Unknown tool {name}", True
        results.append(result)
    return {"messages": [{"role": "user", "content": results}], "todos": todos}


def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


def chat_turn(graph, thread: str, text: str, approve) -> str:
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    while "__interrupt__" in result:
        result = graph.invoke(Command(resume=approve(result["__interrupt__"][0].value)), config)
    last = result["messages"][-1]
    return "".join(b["text"] for b in last["content"] if b["type"] == "text")


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls

    names = sorted(t.get("name", "?") for t in TOOLS)
    if names != ["add_todo", "list_todos", "remove_todo"]:
        print(f"[FAIL] TODO 1: TOOLS should describe add_todo, list_todos, remove_todo. Found: {names}")
        return
    print("[PASS] TODO 1: three tools described")

    try:
        graph = build_graph()
    except Exception as e:
        print(f"[FAIL] The graph could not be built: {type(e).__name__}: {e}")
        return
    if graph.checkpointer is None:
        print("[FAIL] TODO 5: compile with a checkpointer")
        return

    turns = [
        # user text, Claude's scripted replies, approval answer, expected tool results, expected todos
        ("remind me to buy milk and call mom",
         [fake_tool_calls(("t1", "add_todo", {"task": "buy milk"}), ("t2", "add_todo", {"task": "call mom"})),
          fake_text("Added both!")],
         None,
         [{"type": "tool_result", "tool_use_id": "t1", "content": "Added: buy milk"},
          {"type": "tool_result", "tool_use_id": "t2", "content": "Added: call mom"}],
         ["buy milk", "call mom"]),
        ("what's on my list?",
         [fake_tool_calls(("t3", "list_todos", {})), fake_text("You have 2 to-dos.")],
         None,
         [{"type": "tool_result", "tool_use_id": "t3", "content": "1. buy milk\n2. call mom"}],
         ["buy milk", "call mom"]),
        ("remove the first one",
         [fake_tool_calls(("t4", "remove_todo", {"number": 1})), fake_text("Removed it.")],
         "yes",
         [{"type": "tool_result", "tool_use_id": "t4", "content": "Removed: buy milk"}],
         ["call mom"]),
        ("remove call mom too",
         [fake_tool_calls(("t5", "remove_todo", {"number": 1})), fake_text("OK, I kept it.")],
         "no",
         [{"type": "tool_result", "tool_use_id": "t5",
           "content": "The user declined. Nothing was removed.", "is_error": True}],
         ["call mom"]),
    ]

    for text, script, answer, want_results, want_todos in turns:
        asked = []
        def approve(question):
            asked.append(question)
            return answer
        fake = FakeClaude(script)
        client = fake
        try:
            final = chat_turn(graph, "check", text, approve)
            todos = graph.get_state({"configurable": {"thread_id": "check"}}).values.get("todos")
            sent = fake.requests[1]["messages"][-1]["content"] if len(fake.requests) > 1 else None
        except Exception as e:
            print(f"[FAIL] {text!r} crashed: {type(e).__name__}: {e}")
            return
        problems = []
        if sent != want_results:
            problems.append(f"tool results sent to Claude:\n         expected {want_results}\n         got      {sent}")
        if todos != want_todos:
            problems.append(f"todos in state: expected {want_todos}, got {todos}")
        if answer is None and asked:
            problems.append(f"asked for approval but shouldn't have: {asked}")
        if answer is not None and not (len(asked) == 1 and any(t in asked[0] for t in ("buy milk", "call mom"))):
            problems.append(f"expected one approval question naming the task, got {asked}")
        if final != script[-1].content[0].text:
            problems.append(f"chat_turn returned {final!r}")
        if problems:
            print(f"[FAIL] {text!r}")
            for p in problems:
                print(f"       {p}")
            return
        print(f"[PASS] {text!r}")

    print("\nAll tests pass! Now chat with your assistant:")
    print("  .\\.venv\\Scripts\\python final_challenge\\exercise.py live")


def live(pretend=False):
    global client
    from course_helpers import PretendTodoClaude, real_client
    if pretend:
        client = PretendTodoClaude()
        print("Using the PRETEND Claude: free and rule-based. It only understands simple sentences.")
    else:
        client = real_client()
    graph = build_graph()
    print("Your to-do assistant. Talk normally! Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        reply = chat_turn(graph, "live-todos", text, lambda question: input(f"   [approve?] {question} "))
        print(f"Claude: {reply}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
