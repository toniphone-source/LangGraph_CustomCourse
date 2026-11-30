"""
Module 3: Claude as a judge
    rubric + question + answer --build_judge_prompt--> prompt
                                                         |
                       call_claude(..., output_schema=JUDGE_SCHEMA)   (the reply MUST be JSON of that shape)
                                                         |
                                                         v
                               {"reasoning": "...", "verdict": "pass" | "fail"}

    and before you trust it:  judge verdicts vs human verdicts --agreement--> {"agreement": 0.75, ...}

Self-check (free, fake Claude):        .venv/Scripts/python module3_llm_judge/exercise.py
Calibrate (free, pretend judge):       .venv/Scripts/python module3_llm_judge/exercise.py fake
Calibrate (real Claude, needs a key):  .venv/Scripts/python module3_llm_judge/exercise.py live
"""
# --- setup (done for you) ---------------------------------------------------
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # lets us import course files
import json
from course_helpers import EVALS, call_claude, text_of
from evals_library import load_cases   # Module 1, ready-made

client = None
RUBRIC = "Pass only if the answer: gives the correct price, offers no discount, and is polite."
JUDGE_SYSTEM = "You are a strict, fair grader of customer-service answers. You only judge; you never rewrite the answer."
# -----------------------------------------------------------------------------


# TODO 1: the shape the judge's reply must have (a JSON Schema). An object with:
#   "reasoning": a string (FIRST: let the judge think before it decides), "verdict": a string, either "pass" or "fail"
#   Both required, and no other keys ("additionalProperties": False).
#   HINT: an allowed-values list is {"type": "string", "enum": ["pass", "fail"]}
JUDGE_SCHEMA = {}


# TODO 2: build_judge_prompt(rubric, question, answer) -> exactly this text (the XML-style tags keep the parts apart):
#     Grade the answer of a coffee shop assistant.
#     (empty line)
#     <rubric>
#     {rubric}
#     </rubric>
#     (empty line)
#     <question>
#     {question}
#     </question>
#     (empty line)
#     <answer>
#     {answer}
#     </answer>
#     (empty line)
#     Think about each rubric point, then give your verdict.
def build_judge_prompt(rubric, question, answer):
    pass


# TODO 3: judge(client, rubric, question, answer) -> {"reasoning": ..., "verdict": "pass" | "fail"}
#   response = call_claude(client, [{"role": "user", "content": <the prompt>}], system=JUDGE_SYSTEM, output_schema=JUDGE_SCHEMA)
#   - response.stop_reason == "refusal"        -> {"verdict": "fail", "reasoning": "the judge refused to grade"}
#   - json.loads(text_of(response)) fails       -> {"verdict": "fail", "reasoning": "the judge's reply was not valid JSON"}
#     (catch json.JSONDecodeError)
#   - not a dict, or verdict not "pass"/"fail"  -> {"verdict": "fail", "reasoning": "the judge gave no valid verdict"}
#   - otherwise                                 -> the parsed dict
#   A broken judge must never count as a pass.
def judge(client, rubric, question, answer):
    pass


# TODO 4: agreement(judge_verdicts, human_verdicts) -> how much to trust the judge (two lists of "pass"/"fail", same order):
#   {"agreement": share of positions where they're the same (0.0 for empty lists),
#    "false_pass": judge "pass" but human "fail"   (the dangerous one: bad answers slip through),
#    "false_fail": judge "fail" but human "pass"}
#   EXAMPLE
#     agreement(["pass", "fail", "pass"], ["pass", "fail", "fail"]) -> {"agreement": 0.666..., "false_pass": 1, "false_fail": 0}
def agreement(judge_verdicts, human_verdicts):
    pass


# ---------------------------------------------------------------------------
# Running this file: don't edit below this line.
# ---------------------------------------------------------------------------
def check():
    import evals_library as ref
    from course_helpers import FakeClaude, fake_text
    want_schema = ref.JUDGE_SCHEMA
    if JUDGE_SCHEMA != want_schema:
        props = JUDGE_SCHEMA.get("properties", {}) if isinstance(JUDGE_SCHEMA, dict) else {}
        hints = []
        if JUDGE_SCHEMA.get("type") != "object":
            hints.append('"type": "object"')
        if props.get("reasoning") != {"type": "string"}:
            hints.append('"reasoning" must be {"type": "string"}')
        if props.get("verdict") != {"type": "string", "enum": ["pass", "fail"]}:
            hints.append('"verdict" must be a string with enum ["pass", "fail"]')
        if JUDGE_SCHEMA.get("required") != ["reasoning", "verdict"]:
            hints.append('"required": ["reasoning", "verdict"]')
        if JUDGE_SCHEMA.get("additionalProperties") is not False:
            hints.append('"additionalProperties": False')
        print("[FAIL] TODO 1: JUDGE_SCHEMA isn't right yet. Still needed: " + "; ".join(hints or ["no other keys"]))
        return
    print("[PASS] TODO 1: the judge's reply has to be {reasoning, verdict: pass|fail}")
    try:
        got = build_judge_prompt("R", "Q?", "A.")
    except Exception as e:
        print(f"[FAIL] TODO 2 crashed: {type(e).__name__}: {e}")
        return
    if got != ref.build_judge_prompt("R", "Q?", "A."):
        print(f"[FAIL] TODO 2: expected:\n{ref.build_judge_prompt('R', 'Q?', 'A.')}\n       got:\n{got}")
        return
    print("[PASS] TODO 2: the judge prompt keeps rubric, question and answer apart")

    global client
    replies = [('{"reasoning": "Correct price, polite.", "verdict": "pass"}', "end_turn",
                {"reasoning": "Correct price, polite.", "verdict": "pass"}),
               ("Looks good to me!", "end_turn", {"verdict": "fail", "reasoning": "the judge's reply was not valid JSON"}),
               ('{"reasoning": "hmm", "verdict": "maybe"}', "end_turn", {"verdict": "fail", "reasoning": "the judge gave no valid verdict"}),
               ('["pass"]', "end_turn", {"verdict": "fail", "reasoning": "the judge gave no valid verdict"}),
               ("", "refusal", {"verdict": "fail", "reasoning": "the judge refused to grade"})]
    for text, stop, want in replies:
        fake = FakeClaude([fake_text(text, stop_reason=stop)])
        try:
            got = judge(fake, RUBRIC, "How much is a latte?", "A latte costs $3.80.")
        except Exception as e:
            print(f"[FAIL] TODO 3: the judge crashed on the reply {text!r}: {type(e).__name__}: {e}")
            return
        request = fake.requests[0] if fake.requests else {}
        if request.get("output_config", {}).get("format") != {"type": "json_schema", "schema": JUDGE_SCHEMA} \
                or request.get("system") != JUDGE_SYSTEM:
            print("[FAIL] TODO 3: call_claude needs system=JUDGE_SYSTEM and output_schema=JUDGE_SCHEMA")
            return
        if request["messages"] != [{"role": "user", "content": build_judge_prompt(RUBRIC, "How much is a latte?", "A latte costs $3.80.")}]:
            print("[FAIL] TODO 3: send ONE user message with build_judge_prompt(rubric, question, answer)")
            return
        if got != want:
            print(f"[FAIL] TODO 3: for the reply {text!r} (stop_reason {stop!r}) expected {want}, got {got}")
            return
    print("[PASS] TODO 3: the judge returns the verdict, and bad JSON, odd verdicts and refusals count as fail")

    tests = [((["pass", "fail", "pass"], ["pass", "fail", "fail"]), {"agreement": 2 / 3, "false_pass": 1, "false_fail": 0}),
             ((["fail", "fail"], ["pass", "fail"]), {"agreement": 0.5, "false_pass": 0, "false_fail": 1}),
             (([], []), {"agreement": 0.0, "false_pass": 0, "false_fail": 0})]
    for args, want in tests:
        try:
            got = agreement(*args)
        except Exception as e:
            print(f"[FAIL] TODO 4: agreement{args} crashed: {type(e).__name__}: {e}")
            return
        if got != want:
            print(f"[FAIL] TODO 4: agreement{args} should be {want}, got {got}")
            return
    print("[PASS] TODO 4: agreement, false passes and false fails")
    print("\nModule 3 complete! Calibrate the pretend judge:  .\\.venv\\Scripts\\python module3_llm_judge\\exercise.py fake")


def run(live_mode=False):
    from course_helpers import PretendShopClaude, real_client
    judge_client = real_client() if live_mode else PretendShopClaude()
    print(f"Rubric: {RUBRIC}\n")
    rows = load_cases(EVALS / "judge_calibration.jsonl")
    verdicts = []
    for row in rows:
        v = judge(judge_client, RUBRIC, row["question"], row["answer"])
        verdicts.append(v["verdict"])
        flag = "  " if v["verdict"] == row["human"] else "<>"
        print(f"  {flag} judge {v['verdict']:4} | human {row['human']:4} | {row['answer'][:48]:48} | {v['reasoning'][:50]}")
    a = agreement(verdicts, [r["human"] for r in rows])
    print(f"\n  agreement {a['agreement']:.0%}, false passes {a['false_pass']}, false fails {a['false_fail']}")
    print("  (<> marks where the judge and the human disagree)")


if __name__ == "__main__":
    if "live" in sys.argv[1:]:
        run(live_mode=True)
    elif "fake" in sys.argv[1:]:
        run()
    else:
        check()
