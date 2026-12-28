"""Calling Agent: simulates an outbound service reminder call."""

DO_NOT_CALL_PHRASES = (
    "do not call", "don't call", "call mat karo", "phone mat karo",
)

KEYPAD = {
    "1": ("confirm", "Customer selected confirmation."),
    "2": ("cancel", "Customer requested cancellation."),
    "3": ("reschedule", "Customer requested rescheduling."),
}


def calling_agent(state):
    response = str(state.get("call_response", "")).strip()
    text = response.lower().strip(" .!")

    state["call_attempts"] = state.get("call_attempts", 0) + 1

    if text in ("", "no answer", "not answered"):
        status, intent = "no_answer", "unknown"
        message = "Customer did not answer. Response recorded."
    elif any(phrase in text for phrase in DO_NOT_CALL_PHRASES):
        status, intent = "do_not_call", "do_not_call"
        message = "Customer requested no further calls."
    elif text in KEYPAD:
        status = "answered"
        intent, message = KEYPAD[text]
    else:
        status, intent = "invalid_input", "unknown"
        message = f"Invalid keypad response recorded: {response}"

    state["call_status"] = status
    state["intent"] = intent
    state.setdefault("messages", []).append(message)
    return state