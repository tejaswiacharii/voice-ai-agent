"""Quick check of the three agents on harder inputs."""
from agents.calling_agent import calling_agent
from agents.decision_agent import decision_agent
from agents.detail_agent import detail_agent

BASE = ["My fridge is not cooling.", "I live near City Hospital."]

CASES = [
    ("Hindi", [
        "Mera fridge thanda nahi kar raha hai.",
        "Mera ghar City Hospital ke paas hai.",
        "Kal subah 11 baje aana.",
    ], "confirm_visit"),
    ("Vague time", BASE + ["Come sometime after lunch, maybe."],
     "human_handoff"),
    ("Burning smell", BASE + ["There is a burning smell. Come at 2 PM tomorrow."],
     "urgent_human_handoff"),
    ("Changed mind", ["Actually, I will not be home."], "human_handoff"),
]

for name, transcript, expected in CASES:
    state = {"call_response": "1", "transcript": transcript, "messages": []}
    state = decision_agent(detail_agent(calling_agent(state)))
    result = "PASS" if state["decision"] == expected else "FAIL"

    print(f"\n{result}: {name}")
    print("  intent:", state["intent"])
    print("  decision:", state["decision"])
    print("  details:", state["customer_details"])
    print("  handoff reason:", state.get("handoff_reason"))