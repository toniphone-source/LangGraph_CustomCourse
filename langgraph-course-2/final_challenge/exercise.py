"""
Final challenge: a Claude-powered to-do assistant
                 +--------------+
                 v              |
    START --> agent --------> tools     (remove_todo needs approval)
                 |
                 +--> END

Self-check (free, fake Claude):  .venv/Scripts/python final_challenge/exercise.py
Live (real Claude):              .venv/Scripts/python final_challenge/exercise.py live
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

# HINTS for the tool functions:
#   - The list lives in the STATE, not in a global variable, so the functions can't "find" it.
#     Hand it to them as their FIRST parameter:  def add_todo(todos, task): ...
#     A list passed to a function is NOT copied: .append() / .pop() / del inside the
#     function change the same list you passed in.
#   - Return the result TEXT from the table in LESSON.md (e.g. "Added: buy milk"),
#     not the list. Watch the exact spaces and punctuation.
#   - Removing by position:  removed = todos.pop(i)   (removes AND gives it back)
#                        or  del todos[i]          (removes, gives nothing back)
#   - People count from 1, Python counts from 0: "remove #1" means index 0 -> number - 1
#   - list_todos is a TOOL function now, not a node: it takes `todos` and returns text like
#     "1. buy milk\n2. call mom"  (enumerate(todos, start=1) gives you 1, 2, 3...)
def add_todo(todos : list, task : str) -> list:
    todos.append(task)                
    return f"Added: {task}"   

def remove_todo(todos : list,  number: int) -> list:
    item_removed = todos[number-1]
    del todos[number-1]
    return f"Removed: {item_removed}"

def list_todos(todos : list) -> str:
    if todos !=[]:
        lines = []
        for i, todo in enumerate(todos, start=1):   # enumerate gives you 1, 2, 3...
           lines.append(f"{i}. {todo}")
        reply = "\n".join(lines)
        return reply                 
    return "The list is empty."


# TODO 1: describe the three tools (see the table in LESSON.md):
#   add_todo (task: string), list_todos (no inputs), remove_todo (number: integer)
#   HINT: every tool needs 3 MATCHING parts: a function, a description here (its "name"),
#         and an entry in TOOL_FUNCTIONS with exactly the same name -> that function.
#   HINT: a tool with no inputs still needs:  "input_schema": {"type": "object", "properties": {}}
TOOLS = [
    {"name": "add_todo", "description": "Add a task to the todo list.",
     "input_schema": {"type": "object", "properties": {"task": {"type": "string"}},
                      "required": ["task"]}},
    {"name": "remove_todo", "description": "Remove a task from todo list after an approval",
     "input_schema": {"type": "object",
                      "properties": {"number": {"type": "integer"}},
                      "required": ["number"]}},
    {"name": "list_todos","description": "List all the todos.",
    "input_schema": {"type": "object", "properties": {}},
}   
]

TOOL_FUNCTIONS = {"add_todo": add_todo, "remove_todo": remove_todo, "list_todos": list_todos}

class State(TypedDict):
    messages: Annotated[list, operator.add]
    todos: list[str]


# TODO 2: agent (same as Module 4)
def agent(state: State) -> dict:
    response = call_claude(client, state["messages"], system=SYSTEM_PROMPT, tools=TOOLS)
    return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}
    


# TODO 3: route (same as Module 4)
def route(state: State) -> str:
    if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]):
        return "tools"
    return END


# TODO 4: tools
#   - start with a COPY:  todos = list(state.get("todos", []))
#   - for each tool_use block, do the work on `todos` and build a tool_result
#     (exact result texts are in the table in LESSON.md)
#   - remove_todo asks first:  interrupt(f"Claude wants to remove #{number} '{task}'. Approve? (yes/no)")
#   - return {"messages": [ <one user message with all results> ], "todos": todos}
#   HINT: call the tool with your copy FIRST, then Claude's inputs:
#         TOOL_FUNCTIONS[block["name"]](todos, **block["input"])
#   HINT: in the approval question, look up the task with number - 1 (see the hints above)
#   HINT: check your indentation: EVERY tool must run, not only the one inside the
#         `if block["name"] == "remove_todo":` (that was the Module 4 bug)
#   HINT: `continue` skips the rest of this round of the loop, so a declined remove
#         never reaches the line that runs the tool
def tools(state: State) -> dict:
    todos = list(state.get("todos", []))
    last = state["messages"][-1]
    results = []
    for block in last["content"]:
        if block["type"] == "tool_use":
            if block["name"] == "remove_todo":
                number = block["input"]["number"]
                task = todos[number-1]
                answer = interrupt(f"Claude wants to remove #{number} '{task}'. Approve? (yes/no)")
                if answer.lower() != "yes":
                    results.append({"type": "tool_result", "tool_use_id": block["id"],"content": "The user declined. Nothing was removed.", "is_error": True})
                    continue
            result = TOOL_FUNCTIONS[block["name"]](todos,**block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": str(result)})
    return {"messages": [{"role": "user", "content": results}],"todos": todos}  


# TODO 5: build the graph (with a checkpointer!)
def build_graph():
    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=InMemorySaver())


# TODO 6: chat_turn (same as Module 4)
#   HINT: you can copy your Module 4 chat_turn as it is: invoke, then
#         `while "__interrupt__" in result:` ask approve(question) and resume with Command(resume=answer)
def chat_turn(graph, thread: str, text: str, approve) -> str:
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke({"messages": [{"role": "user", "content": text}]}, config)
    while "__interrupt__" in result:
        question = result["__interrupt__"][0].value
        answer = approve(question)        # approve is a function that asks the person
        result = graph.invoke(Command(resume=answer), config)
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
