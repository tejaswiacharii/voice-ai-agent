"""Decision Agent: picks an outcome and updates the schedule."""
from database.scheduling import apply_schedule


def _decide(state):
    """Returns (decision, one-line reason, needs human)."""
    intent = state.get("intent", "unknown")
    status = state.get("call_status", "")
    details = state.get("customer_details", {})

    if intent == "do_not_call":
        return "do_not_call", "Customer requested no further calls.", False
    if status == "no_answer":
        return "retry_later", "Customer did not answer the call.", False
    if status == "invalid_input":
        return (
            "retry_or_human_review",
            "Customer entered an invalid keypad response.", False,
        )
    if details.get("urgency") == "safety_critical":
        return (
            "urgent_human_handoff",
            "Safety risk requires immediate human review.", True,
        )
    if intent == "cancel":
        return "cancel_visit", "Customer requested cancellation.", False
    if state.get("human_handoff") or details.get("needs_human"):
        return (
            "human_handoff",
            "Customer information is incomplete or unclear.", True,
        )
    if intent == "confirm":
        return "confirm_visit", "Customer confirmed the visit.", False
    if intent == "reschedule":
        return "reschedule_visit", "Customer asked for a new time.", False
    return "human_handoff", "Customer intent is not clear.", True


def decision_agent(state):
    decision, reason, needs_human = _decide(state)
    state["decision"] = decision
    state["decision_reason"] = reason

    if needs_human:
        state["human_handoff"] = True
        state["handoff_reason"] = state.get("handoff_reason") or reason

    if state.get("use_database"):
        apply_schedule(state)

    return state