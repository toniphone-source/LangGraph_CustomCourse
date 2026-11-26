"""
Ready-made skill machinery for LangGraph Course 5.

These are working versions of what YOU build in Modules 1-3 (reading SKILL.md files, the skill
catalog, loading skills on demand, skills that bring tools). The final challenge imports them from
here. Treat this file like a solution: finish Modules 1-3 before reading it.
"""
import importlib.util
import operator
import pathlib
from typing import Annotated, TypedDict

COURSE = pathlib.Path(__file__).resolve().parent
SKILLS_DIR = COURSE / "skills"


# ---------------------------------------------------------------------------
# Module 1: reading skills from disk
# ---------------------------------------------------------------------------
def split_frontmatter(text):
    """'---\\nname: x\\ndescription: y\\n---\\nbody' -> ({'name': 'x', 'description': 'y'}, 'body')"""
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a '---' line")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("SKILL.md frontmatter has no closing '---' line")
    meta = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    body = text[end + 4:].strip()
    return meta, body


def load_skill(folder):
    """One skill folder -> {"name", "description", "instructions", "folder", "files"}"""
    folder = pathlib.Path(folder)
    meta, body = split_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"))
    files = sorted(p.name for p in folder.iterdir()
                   if p.is_file() and p.name != "SKILL.md" and p.suffix != ".pyc")
    return {"name": meta["name"], "description": meta["description"], "instructions": body,
            "folder": folder, "files": files}


def load_catalog(*skills_dirs):
    """Every subfolder with a SKILL.md, in every given directory -> {name: skill}, sorted by name."""
    skills = []
    for skills_dir in skills_dirs:
        for folder in sorted(pathlib.Path(skills_dir).iterdir()):
            if (folder / "SKILL.md").exists():
                skills.append(load_skill(folder))
    return {s["name"]: s for s in sorted(skills, key=lambda s: s["name"])}


def catalog_text(catalog):
    """The short list Claude always sees: one '- name: description' line per skill."""
    return "\n".join(f"- {s['name']}: {s['description']}" for s in catalog.values())


# ---------------------------------------------------------------------------
# Module 2: the system prompt and the load_skill tool
# ---------------------------------------------------------------------------
BASE_SYSTEM = ("You are the assistant of Cerro Verde Coffee, a small coffee shop. "
               "Keep answers short.")

LOAD_SKILL_TOOL = {
    "name": "load_skill",
    "description": ("Load a skill's full instructions. Call this BEFORE doing a task that matches a skill's "
                    "description, then follow the instructions it returns."),
    "input_schema": {
        "type": "object",
        "properties": {"name": {"type": "string", "description": "The skill's name, from the list of skills"}},
        "required": ["name"],
    },
}


def build_system_prompt(catalog):
    return (f"{BASE_SYSTEM}\n\nYou have these skills. When a request matches one, load it with the "
            f"load_skill tool first, then follow its instructions.\n{catalog_text(catalog)}")


# ---------------------------------------------------------------------------
# Module 3: skills that bring files and tools
# ---------------------------------------------------------------------------
READ_FILE_TOOL = {
    "name": "read_skill_file",
    "description": "Read one of the extra files of a LOADED skill, e.g. a policy or a rate table it mentions.",
    "input_schema": {
        "type": "object",
        "properties": {"skill": {"type": "string"}, "filename": {"type": "string"}},
        "required": ["skill", "filename"],
    },
}


def load_skill_tools(skill):
    """Import the skill's tools.py (if any) -> list of (tool description, function)."""
    path = skill["folder"] / "tools.py"
    if not path.exists():
        return []
    spec = importlib.util.spec_from_file_location(f"skill_tools_{skill['name'].replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [(tool, getattr(module, tool["name"])) for tool in module.TOOLS]


def read_skill_file(catalog, loaded, skill_name, filename):
    """Only files that the skill really has, and only for loaded skills: no '../' tricks."""
    if skill_name not in loaded:
        return f"Load the skill {skill_name!r} first.", True
    skill = catalog[skill_name]
    if filename not in skill["files"] or filename == "tools.py":
        return f"{skill_name} has no readable file {filename!r}. Files: {', '.join(skill['files'])}", True
    return (skill["folder"] / filename).read_text(encoding="utf-8"), False


def build_skill_agent(get_client, *skills_dirs, checkpointer=None):
    """The complete Module 3 agent: START -> agent <-> tools -> END, skills loaded on demand."""
    from langgraph.graph import StateGraph, START, END
    from course_helpers import call_claude

    catalog = load_catalog(*(skills_dirs or (SKILLS_DIR,)))
    skill_tools = {name: load_skill_tools(skill) for name, skill in catalog.items()}
    system = build_system_prompt(catalog)

    class State(TypedDict):
        messages: Annotated[list, operator.add]
        loaded: Annotated[list, operator.add]

    def tools_for(state):
        offered = [LOAD_SKILL_TOOL, READ_FILE_TOOL]
        for name in state.get("loaded", []):
            offered += [tool for tool, _ in skill_tools[name]]
        return offered

    def agent(state):
        response = call_claude(get_client(), state["messages"], system=system, tools=tools_for(state))
        return {"messages": [{"role": "assistant", "content": [b.to_dict() for b in response.content]}]}

    def tools(state):
        loaded = list(state.get("loaded", []))
        newly_loaded, results = [], []
        for block in state["messages"][-1]["content"]:
            if block["type"] != "tool_use":
                continue
            name, args, error = block["name"], block["input"], False
            if name == "load_skill":
                skill = args.get("name")
                if skill not in catalog:
                    content, error = f"Unknown skill {skill!r}. Skills: {', '.join(catalog)}", True
                elif skill in loaded:
                    content = f"{skill} is already loaded."
                else:
                    content = catalog[skill]["instructions"]
                    loaded.append(skill)
                    newly_loaded.append(skill)
            elif name == "read_skill_file":
                content, error = read_skill_file(catalog, loaded, args.get("skill"), args.get("filename"))
            else:
                functions = {t["name"]: f for s in loaded for t, f in skill_tools[s]}
                if name in functions:
                    content = str(functions[name](**args))
                else:
                    content, error = f"Tool {name!r} is not available. Load its skill first.", True
            result = {"type": "tool_result", "tool_use_id": block["id"], "content": content}
            if error:
                result["is_error"] = True
            results.append(result)
        return {"messages": [{"role": "user", "content": results}], "loaded": newly_loaded}

    def route(state):
        return "tools" if any(b["type"] == "tool_use" for b in state["messages"][-1]["content"]) else END

    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", tools)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=checkpointer)
