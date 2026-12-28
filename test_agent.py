
from agents.calling_agent import calling_agent
from agents.detail_agent import detail_agent
from agents.decision_agent import decision_agent

state = {
    "customer_id": "C001",
    "customer_name": "Test Customer",
    "call_response": "1",
    "transcript": [
        "My washing machine is making a loud noise.",
        "I live near Marathahalli Bridge.",
        "Please come tomorrow at 2 PM."
    ],
    "messages": []
}

state = calling_agent(state)
state = detail_agent(state)
state = decision_agent(state)

print("\nCALL STATUS:", state.get("call_status"))
print("INTENT:", state.get("intent"))
print("CUSTOMER DETAILS:", state.get("customer_details"))
print("DECISION:", state.get("decision"))
print("REASON:", state.get("decision_reason"))
print("HUMAN HANDOFF:", state.get("human_handoff", False))
print("HANDOFF REASON:", state.get("handoff_reason"))