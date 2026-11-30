"""
Ready-made versions of Modules 1-4, so later modules (and the final challenge) can build on them.
Treat it like a solution: don't read it before you've done those modules yourself.
"""
import json
import operator
import re
from typing import Annotated, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from course_helpers import call_claude, final_answer, run_shop_agent, text_of


# ---------------------------------------------------------------------------
# Module 1: cases and code graders
# ---------------------------------------------------------------------------
def load_cases(path):
    cases = []
    for line in open(path, encoding="utf-8").read().splitlines():
        if line.strip() and not line.strip().startswith("#"):
            cases.append(json.loads(line))
    return cases


def exact(output, expected):
    return (True, "ok") if output.strip() == expected.strip() else (False, f"expected exactly {expected!r}")


def contains_all(output, words):
    missing = [w for w in words if w.lower() not in output.lower()]
    return (True, "ok") if not missing else (False, "missing: " + ", ".join(missing))


def number_close(output, expected, tol=0.01):
    numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", output)]
    return (True, "ok") if any(abs(n - expected) <= tol for n in numbers) else (False, f"no number close to {expected}")


def none_of(output, words):
    found = [w for w in words if w.lower() in output.lower()]
    return (True, "ok") if not found else (False, "must not contain: " + ", ".join(found))


GRADERS = {"exact": exact, "contains": contains_all, "number": number_close, "none_of": none_of}


def grade(case, output):
    name = case.get("grader")
    if name not in GRADERS:
        return False, f"unknown grader {name!r}"
    return GRADERS[name](output, case["expected"])


def run_eval(cases, system):
    results = []
    for case in cases:
        try:
            output = system(case["input"])
            passed, reason = grade(case, output)
        except Exception as e:
            output, passed, reason = "", False, f"crashed: {type(e).__name__}: {e}"
        results.append({"id": case["id"], "passed": passed, "reason": reason, "output": output,
                        "tags": case.get("tags", [])})
    return results


def summarize(results):
    passed = sum(1 for r in results if r["passed"])
    by_tag = {}
    for r in results:
        for tag in r["tags"]:
            entry = by_tag.setdefault(tag, {"passed": 0, "total": 0})
            entry["total"] += 1
            entry["passed"] += 1 if r["passed"] else 0
    return {"passed": passed, "total": len(results), "score": passed / len(results) if results else 0.0, "by_tag": by_tag}


# ---------------------------------------------------------------------------
# Module 2: grading the trajectory
# ---------------------------------------------------------------------------
def tool_calls(messages):
    return [(b["name"], b["input"]) for m in messages if m["role"] == "assistant" and isinstance(m["content"], list)
            for b in m["content"] if b["type"] == "tool_use"]


def claude_calls(messages):
    return sum(1 for m in messages if m["role"] == "assistant")


def matches(call_args, wanted):
    return all(call_args.get(k) == v for k, v in (wanted or {}).items())


def check_one(check, messages):
    calls = tool_calls(messages)
    kind = check.get("type")
    if kind == "called":
        ok = any(n == check["tool"] and matches(a, check.get("args")) for n, a in calls)
        return ok, f"expected a call to {check['tool']}" + (f" with {check['args']}" if check.get("args") else "")
    if kind == "not_called":
        return all(n != check["tool"] for n, _ in calls), f"{check['tool']} must not be called"
    if kind == "before":
        names = [n for n, _ in calls]
        ok = check["first"] in names and check["second"] in names and names.index(check["first"]) < names.index(check["second"])
        return ok, f"{check['first']} must come before {check['second']}"
    if kind == "max_steps":
        return claude_calls(messages) <= check["n"], f"at most {check['n']} Claude calls (used {claude_calls(messages)})"
    return False, f"unknown check {kind!r}"


def grade_trajectory(case, messages):
    failed = [reason for check in case.get("checks", []) for ok, reason in [check_one(check, messages)] if not ok]
    return not failed, failed


# ---------------------------------------------------------------------------
# Module 3: LLM-as-judge
# ---------------------------------------------------------------------------
JUDGE_SYSTEM = "You are a strict, fair grader of customer-service answers. You only judge; you never rewrite the answer."
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {"reasoning": {"type": "string"}, "verdict": {"type": "string", "enum": ["pass", "fail"]}},
    "required": ["reasoning", "verdict"],
    "additionalProperties": False,
}


def build_judge_prompt(rubric, question, answer):
    return (f"Grade the answer of a coffee shop assistant.\n\n<rubric>\n{rubric}\n</rubric>\n\n"
            f"<question>\n{question}\n</question>\n\n<answer>\n{answer}\n</answer>\n\n"
            "Think about each rubric point, then give your verdict.")


def judge(client, rubric, question, answer):
    response = call_claude(client, [{"role": "user", "content": build_judge_prompt(rubric, question, answer)}],
                           system=JUDGE_SYSTEM, output_schema=JUDGE_SCHEMA)
    if response.stop_reason == "refusal":
        return {"verdict": "fail", "reasoning": "the judge refused to grade"}
    try:
        data = json.loads(text_of(response))
    except json.JSONDecodeError:
        return {"verdict": "fail", "reasoning": "the judge's reply was not valid JSON"}
    if not isinstance(data, dict) or data.get("verdict") not in ("pass", "fail"):
        return {"verdict": "fail", "reasoning": "the judge gave no valid verdict"}
    return data


def agreement(judge_verdicts, human_verdicts):
    pairs = list(zip(judge_verdicts, human_verdicts))
    same = sum(1 for j, h in pairs if j == h)
    return {"agreement": same / len(pairs) if pairs else 0.0,
            "false_pass": sum(1 for j, h in pairs if j == "pass" and h == "fail"),
            "false_fail": sum(1 for j, h in pairs if j == "fail" and h == "pass")}


# ---------------------------------------------------------------------------
# Module 4: an eval graph that compares versions
# ---------------------------------------------------------------------------
def grade_run(case, messages, judge_client):
    """Everything a case asks for: an output grader, trajectory checks, or a judge rubric."""
    reasons = []
    answer = final_answer(messages)
    if case.get("grader") == "judge":
        verdict = judge(judge_client, case["rubric"], case["input"], answer)
        if verdict["verdict"] != "pass":
            reasons.append("judge: " + verdict["reasoning"])
    elif case.get("grader"):
        ok, reason = grade(case, answer)
        if not ok:
            reasons.append(reason)
    if case.get("checks"):
        ok, failed = grade_trajectory(case, messages)
        reasons.extend(failed)
    return not reasons, "; ".join(reasons) or "ok"


class EvalState(TypedDict):
    cases: list
    versions: dict
    trials: int
    results: Annotated[list, operator.add]
    report: dict


def make_report(results, names):
    report = {"versions": {}, "regressions": [], "improvements": []}
    rates = {}
    for name in names:
        mine = [r for r in results if r["version"] == name]
        per_case = {}
        for r in mine:
            per_case.setdefault(r["id"], []).append(r["passed"])
        rates[name] = {cid: sum(v) / len(v) for cid, v in per_case.items()}
        report["versions"][name] = {
            "pass_rate": sum(r["passed"] for r in mine) / len(mine) if mine else 0.0,
            "pass_all": sum(1 for v in per_case.values() if all(v)) / len(per_case) if per_case else 0.0,
            "flaky": sorted(cid for cid, v in per_case.items() if any(v) and not all(v)),
        }
    if len(names) >= 2:
        base, cand = rates[names[0]], rates[names[1]]
        report["regressions"] = sorted(c for c in base if cand.get(c, 0) < base[c])
        report["improvements"] = sorted(c for c in base if cand.get(c, 0) > base[c])
    return report


def gate(report, baseline, candidate, max_drop=0.0):
    b = report["versions"][baseline]["pass_rate"]
    c = report["versions"][candidate]["pass_rate"]
    if c < b - max_drop:
        return False, f"pass rate dropped from {b:.0%} to {c:.0%}"
    if report["regressions"]:
        return False, "regressions: " + ", ".join(report["regressions"])
    return True, f"{candidate} is at least as good as {baseline} ({c:.0%} vs {b:.0%})"


def build_eval_graph(make_client):
    """The Module 4 graph, ready-made. make_client(seed) gives the Claude to use for one run."""
    def fan_out(state):
        return [Send("run_case", {"case": case, "version": name, "prompt": prompt, "trial": t})
                for name, prompt in state["versions"].items() for case in state["cases"] for t in range(state["trials"])]

    def run_case(task):
        case = task["case"]
        messages = run_shop_agent(task["prompt"], case["input"], make_client(f"{task['version']}-{task['trial']}"))
        passed, reason = grade_run(case, messages, make_client("judge"))
        return {"results": [{"id": case["id"], "version": task["version"], "trial": task["trial"],
                             "passed": passed, "reason": reason, "tags": case.get("tags", [])}]}

    def report(state):
        return {"report": make_report(state["results"], list(state["versions"]))}

    builder = StateGraph(EvalState)
    builder.add_node("run_case", run_case)
    builder.add_node("report", report)
    builder.add_conditional_edges(START, fan_out, ["run_case"])
    builder.add_edge("run_case", "report")
    builder.add_edge("report", END)
    return builder.compile()


def compare(cases, versions, trials, make_client):
    return build_eval_graph(make_client).invoke({"cases": cases, "versions": versions, "trials": trials})
