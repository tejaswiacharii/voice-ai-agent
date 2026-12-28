"""The eight required scenarios, run against the real system."""
from datetime import datetime
from pathlib import Path

from database.mock_data import seed
from database.postgres import create_database_if_missing, create_tables
from database.scheduling import is_do_not_call
from graph.runner import run_call

HOME = "I live near City Hospital."
BASE = ["My fridge is not cooling.", HOME]

# (title, customer, keypad, transcript, decision, handoff, extra check)
TESTS = [
    ("Customer presses 7", "C001", "7", [],
     "retry_or_human_review", False, None),
    ("Customer does not answer", "C002", "", [],
     "retry_later", False, None),
    ("Presses 1, then will not be home", "C003", "1",
     ["Actually, I will not be home."],
     "human_handoff", True,
     lambda r: r["intent"] == "reschedule"),
    ("Vague time", "C004", "1",
     BASE + ["Come sometime after lunch, maybe."],
     "human_handoff", True,
     lambda r: "preferred_time" in r["missing_fields"]),
    ("Requested slot is full", "C007", "3",
     BASE + ["Please come tomorrow at 11 AM."],
     "human_handoff", True,
     lambda r: "full" in r["decision_reason"]),
    ("Burning smell", "C006", "1",
     BASE + ["There is a burning smell. Come tomorrow at 11 AM."],
     "urgent_human_handoff", True, None),
    ("Price not in knowledge base", "C008", "1",
     ["My chimney is not working.", HOME,
      "Please come tomorrow at 2 PM.",
      "How much will a chimney motor replacement cost?"],
     "confirm_visit", True,
     lambda r: "not available" in r["agent_response"]),
    ("Do not call again", "C005", "1", ["Do not call again."],
     "do_not_call", False,
     lambda r: is_do_not_call("C005")),
]


def run_test(number, title, customer, keypad, transcript,
             decision, handoff, extra):
    spoken = " / ".join(transcript) or "(nothing)"
    lines = [
        f"## Test {number}: {title}",
        f"- Input: customer {customer}, keypad '{keypad}', said: {spoken}",
    ]
    try:
        result = run_call(customer, keypad, transcript)
        actual = result.get("human_handoff", False)
        why = result.get("handoff_reason") or ""
        passed = (
            result["decision"] == decision
            and actual == handoff
            and "failed" not in why  # an API error must not count as a pass
            and (extra is None or bool(extra(result)))
        )
        lines += [
            f"- Agent response: {result['agent_response']}",
            f"- Final decision: {result['decision']}",
            f"- Reason: {result['decision_reason']}",
            f"- Human handoff: {'Yes' if actual else 'No'} {why}",
        ]
    except Exception as error:
        passed = False
        lines.append(f"- Error: {error}")

    lines.append(f"- Result: {'PASS' if passed else 'FAIL'}")
    return passed, "\n".join(lines)


if __name__ == "__main__":
    create_database_if_missing()
    create_tables()
    seed()  # start every run from the same schedule

    outcomes = [run_test(i, *test) for i, test in enumerate(TESTS, 1)]
    total = sum(passed for passed, _ in outcomes)
    report = "\n\n".join(
        [
            "# Test results",
            f"Run on {datetime.now():%d %B %Y, %H:%M}. "
            f"Passed {total} of {len(TESTS)}.",
        ]
        + [text for _, text in outcomes]
    )

    output = Path(__file__).resolve().parents[1] / "docs" / "test_results.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text(report + "\n", encoding="utf-8")
    print(report)