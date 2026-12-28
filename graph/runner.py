"""Runs one call from start to finish and saves it."""
from uuid import uuid4

from database.mongodb import save_case
from database.scheduling import is_do_not_call
from graph.workflow import workflow

CALL_PROMPT = (
    "Hello, this is your appliance repair service. Press 1 to confirm "
    "tomorrow's visit, 2 to cancel, or 3 to reschedule."
)

REPLIES = {
    "confirm_visit": "Your visit is confirmed.",
    "reschedule_visit": "Your visit has been rescheduled.",
    "cancel_visit": "Your visit has been cancelled.",
    "retry_later": "No answer received. We will try again later.",
    "retry_or_human_review": (
        "Invalid choice. Please press 1 to confirm, 2 to cancel, "
        "or 3 to reschedule."
    ),
    "do_not_call": "We have noted your request and will not call you again.",
    "human_handoff": (
        "Thank you. A team member will call you to confirm the details."
    ),
    "urgent_human_handoff": (
        "Please stop using the appliance and switch off the power if it is "
        "safe. A team member will contact you urgently."
    ),
}


def reply_for(result):
    reply = REPLIES[result["decision"]]
    if result.get("assigned_slot"):
        reply += f" Slot: {result['assigned_slot']}."
    if result.get("faq_answer"):
        reply += " " + result["faq_answer"]
    return reply


def run_call(customer_id, keypad, transcript=None):
    call_id = f"CALL-{uuid4().hex[:8]}"
    state = {
        "customer_id": customer_id,
        "call_response": keypad,
        "transcript": transcript or [],
        "messages": [],
        "use_database": True,
    }

    if is_do_not_call(customer_id):
        result = {
            **state,
            "call_status": "not_called",
            "decision": "do_not_call",
            "decision_reason": "Customer is on the do-not-call list.",
        }
    else:
        state["messages"] = [f"Agent: {CALL_PROMPT}"]
        result = workflow.invoke(state)

    result["agent_response"] = reply_for(result)
    result["messages"] = result["messages"] + [
        f"Agent: {result['agent_response']}"
    ]
    save_case(call_id, result)
    return result