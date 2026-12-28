"""Checks cancellation, rescheduling, full slots and do-not-call."""
from database.postgres import get_tomorrow_schedule
from graph.runner import run_call

BASE = ["My fridge is not cooling.", "I live near City Hospital."]

CASES = [
    ("Cancel", "C002", "2", [], "cancel_visit"),
    ("Full slot", "C007", "3",
     BASE + ["Please come tomorrow at 11 AM instead."], "human_handoff"),
    ("Reschedule", "C001", "3",
     BASE + ["Please come tomorrow at 4 PM instead."], "reschedule_visit"),
    ("Confirm", "C003", "1",
     BASE + ["Please come tomorrow at 9 AM."], "confirm_visit"),
    ("Do not call", "C005", "Do not call again.", [], "do_not_call"),
    ("Call again", "C005", "1", [], "do_not_call"),
]

for name, customer_id, keypad, transcript, expected in CASES:
    result = run_call(customer_id, keypad, transcript)
    status = "PASS" if result["decision"] == expected else "FAIL"
    print(f"\n{status}: {name} -> {result['decision']}")
    print("  reason:", result["decision_reason"])
    for message in result["messages"]:
        if "got the" in message:
            print("  waiting list:", message)

print("\nTomorrow's schedule:")
for row in get_tomorrow_schedule():
    print(f"{row['technician']} ({row['total_visits']}): {row['schedule']}")