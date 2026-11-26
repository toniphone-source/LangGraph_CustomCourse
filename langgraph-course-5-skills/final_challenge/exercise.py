"""
Final challenge: write your own skill
    You don't edit this file. You write  final_challenge/my_skills/brew-ratio/SKILL.md  and  tools.py.
    This file checks your skill, then runs the ready-made skill agent with it.

Check your skill (free):           .venv/Scripts/python final_challenge/exercise.py
Chat (free, pretend Claude):       .venv/Scripts/python final_challenge/exercise.py fake
Live (real Claude, needs a key):   .venv/Scripts/python final_challenge/exercise.py live
"""
import os
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
from langgraph.checkpoint.memory import InMemorySaver
from course_helpers import last_text
from skills_library import SKILLS_DIR, build_skill_agent, load_catalog, load_skill, load_skill_tools

MY_SKILLS = pathlib.Path(os.environ.get("MY_SKILLS_DIR") or pathlib.Path(__file__).resolve().parent / "my_skills")
client = None


def check():
    global client
    from course_helpers import FakeClaude, fake_text, fake_tool_calls, node_path

    folder = MY_SKILLS / "brew-ratio"
    try:
        skill = load_skill(folder)
    except Exception as e:
        print(f"[FAIL] Could not read {folder / 'SKILL.md'}: {type(e).__name__}: {e}")
        return
    description = skill["description"]
    if skill["name"] != "brew-ratio":
        print(f"[FAIL] SKILL.md: name should be 'brew-ratio' (the folder's name), got {skill['name']!r}")
        return
    if "TODO" in description or len(description) < 40 or "use when" not in description.lower():
        print(f"[FAIL] SKILL.md: the description should say what the skill does, plus a sentence starting with 'Use when'")
        print(f"       (at least 40 characters, no TODO). Now: {description!r}")
        return
    print(f"[PASS] SKILL.md description: {description}")
    steps = re.findall(r"^\s*\d+\.\s+\S", skill["instructions"], re.MULTILINE)
    if "TODO" in skill["instructions"] or len(steps) < 3 or "brew_ratio" not in skill["instructions"]:
        print("[FAIL] SKILL.md instructions: write at least 3 numbered steps (1. 2. 3.), mention the brew_ratio tool,")
        print("       and remove the TODO line")
        return
    print(f"[PASS] SKILL.md instructions: {len(steps)} numbered steps that mention brew_ratio")

    try:
        pairs = load_skill_tools(skill)
    except Exception as e:
        print(f"[FAIL] tools.py could not be loaded: {type(e).__name__}: {e}")
        return
    if [t.get("name") for t, _ in pairs] != ["brew_ratio"]:
        print(f"[FAIL] tools.py: TOOLS should describe exactly one tool named 'brew_ratio', got {[t.get('name') for t, _ in pairs]}")
        return
    tool, function = pairs[0]
    props = tool.get("input_schema", {}).get("properties", {})
    if (not tool.get("description") or props.get("water_ml", {}).get("type") != "number"
            or props.get("method", {}).get("type") != "string"
            or sorted(props.get("method", {}).get("enum", [])) != ["espresso", "filter", "french press"]
            or sorted(tool["input_schema"].get("required", [])) != ["method", "water_ml"]):
        print("[FAIL] tools.py: the brew_ratio description needs a description, 'method' (string with "
              "enum espresso/filter/french press) and 'water_ml' (number), both required")
        return
    print("[PASS] tools.py: brew_ratio tool described (method is limited to 3 values with enum)")
    cases = [(("filter", 480), "30 g of coffee for 480 ml of water (filter, ratio 1:16)"),
             (("espresso", 36), "18 g of coffee for 36 ml of water (espresso, ratio 1:2)"),
             (("french press", 450), "30 g of coffee for 450 ml of water (french press, ratio 1:15)"),
             (("filter", 500), "31.2 g of coffee for 500 ml of water (filter, ratio 1:16)"),
             (("aeropress", 200), "Unknown method 'aeropress'. Choose espresso, filter or french press.")]
    for args, want in cases:
        try:
            got = function(*args)
        except Exception as e:
            print(f"[FAIL] brew_ratio{args} crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] brew_ratio{args}: expected {want!r}\n       got {got!r}")
            return
    print("[PASS] brew_ratio gives the right grams for all 3 methods (and refuses unknown ones)")

    fake = FakeClaude([
        fake_tool_calls(("toolu_1", "load_skill", {"name": "brew-ratio"})),
        fake_tool_calls(("toolu_2", "brew_ratio", {"method": "filter", "water_ml": 480})),
        fake_text("Use 30 g of coffee for 480 ml of water."),
    ])
    client = fake
    graph = build_skill_agent(lambda: client, SKILLS_DIR, MY_SKILLS, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "check"}}
    try:
        node_path(graph, {"messages": [{"role": "user", "content": "How much coffee for 480 ml of filter?"}]}, config)
    except Exception as e:
        print(f"[FAIL] The agent crashed with your skill: {type(e).__name__}: {e}")
        return
    system = fake.requests[0].get("system", "")
    sent = fake.requests[2]["messages"][-1]["content"][0].get("content") if len(fake.requests) > 2 else None
    if f"- brew-ratio: {description}" in system and sent == cases[0][1]:
        print("[PASS] The agent found your skill in its catalog, loaded it, and ran brew_ratio. No graph changes needed!")
    else:
        print(f"[FAIL] The agent didn't use your skill as expected (tool answer sent back: {sent!r})")
        return
    print("\nYour skill works! Chat with all the skills for free:")
    print("  .\\.venv\\Scripts\\python final_challenge\\exercise.py fake")


def live(pretend=False):
    global client
    from course_helpers import PretendSkillClaude, real_client
    if pretend:
        client = PretendSkillClaude()
        print("Using the PRETEND Claude: free and rule-based. It loads the best-matching skill and uses its tools.")
    else:
        client = real_client()
    graph = build_skill_agent(lambda: client, SKILLS_DIR, MY_SKILLS, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "live-skills"}}
    print(f"Skills: {', '.join(load_catalog(SKILLS_DIR, MY_SKILLS))}. Type 'quit' to exit.\n")
    while True:
        text = input("You: ")
        if text.strip().lower() == "quit":
            break
        for step in graph.stream({"messages": [{"role": "user", "content": text}]}, config, stream_mode="updates"):
            for block in (step.get("agent") or {}).get("messages", [{}])[0].get("content", []):
                if block.get("type") == "tool_use":
                    print(f"   [{block['name']}({block['input']})]")
        print(f"Claude: {last_text(graph.get_state(config).values)}\n")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        live()
    elif "fake" in sys.argv[1:]:
        live(pretend=True)
    else:
        check()
