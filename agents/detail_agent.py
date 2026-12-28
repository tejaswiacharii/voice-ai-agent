"""Detail Agent: turns the customer's words into structured data."""
import os
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(ENV_FILE, override=True, encoding="utf-8-sig")

# Backup safety check, in case the LLM misses a dangerous case.
SAFETY_WORDS = (
    "burning", "smoke", "spark", "electric shock", "gas leak",
    "jalne", "dhuan", "जलने", "धुआं", "धुआँ", "चिंगारी", "करंट",
)

REQUIRED_FIELDS = ("appliance_problem", "address_landmark", "preferred_time")


class Extraction(BaseModel):
    """The fields the LLM must return."""

    appliance_problem: Optional[str] = Field(
        description="Appliance and its problem in English, or null"
    )
    address_landmark: Optional[str] = Field(
        description="Address or landmark in English, or null"
    )
    preferred_time: Optional[str] = Field(
        description="Preferred visit day and time in English, or null"
    )
    time_is_vague: bool = Field(
        description="True if the time is uncertain or not specific"
    )
    language: Literal["english", "hindi", "mixed"]
    urgency: Literal["normal", "urgent", "safety_critical"]
    latest_intent: Literal[
        "no_change", "confirm", "cancel", "reschedule", "do_not_call"
    ] = Field(description="What the customer's latest words ask for")
    is_unclear: bool = Field(
        description="True if the words are contradictory or hard to understand"
    )


PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        "Extract home appliance repair details from the customer's words. "
        "The customer may speak Hindi, Hinglish or English. "
        "Return values in English. Never invent missing information.\n"
        "Set latest_intent only if the words clearly change or state the "
        "visit plan. If the customer will not be available but does not ask "
        "to cancel, use reschedule. If they ask not to be called again, use "
        "do_not_call. Otherwise use no_change.\n"
        "Words like maybe, sometime or after lunch make the time vague.\n"
        "Burning smell, smoke, sparks, shock or gas leak is safety_critical.",
    ),
    ("human", "Customer said:\n{conversation}"),
])


def _hand_off(state, reason):
    state["human_handoff"] = True
    state["handoff_reason"] = reason
    return state


def detail_agent(state):
    state["customer_details"] = {}
    state["missing_fields"] = []

    # No follow-up for unanswered, invalid or do-not-call cases.
    if state.get("call_status") != "answered":
        return state

    transcript = state.get("transcript", [])
    if not transcript:
        if state.get("intent") == "cancel":
            return state
        return _hand_off(state, "No customer details provided.")

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return _hand_off(state, "Groq API key is missing.")

    conversation = "\n".join(transcript)

    try:
        llm = ChatGroq(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            api_key=api_key,
            temperature=0,
        )
        chain = PROMPT | llm.with_structured_output(
            Extraction, method="json_schema"
        )
        details = chain.invoke({"conversation": conversation}).model_dump()
    except Exception as error:
        if any(word in conversation.lower() for word in SAFETY_WORDS):
            state["customer_details"] = {"urgency": "safety_critical"}
        return _hand_off(state, f"Detail extraction failed: {error}")

    # A later spoken answer overrides the keypad choice.
    latest = details.pop("latest_intent")
    if latest != "no_change" and latest != state.get("intent"):
        state.setdefault("messages", []).append(
            f"Spoken response changed intent to {latest}."
        )
        state["intent"] = latest
        if latest == "do_not_call":
            state["call_status"] = "do_not_call"

    if any(word in conversation.lower() for word in SAFETY_WORDS):
        details["urgency"] = "safety_critical"

    time_is_vague = details.pop("time_is_vague")
    is_unclear = details.pop("is_unclear")
    missing = [name for name in REQUIRED_FIELDS if not details[name]]
    if time_is_vague and "preferred_time" not in missing:
        missing.append("preferred_time")

    # Cancelled customers do not need appointment details.
    if state.get("intent") in ("cancel", "do_not_call"):
        missing, is_unclear = [], False

    risky = details["urgency"] != "normal"
    details["missing_fields"] = missing
    details["needs_human"] = bool(risky or missing or is_unclear)

    state["customer_details"] = details
    state["missing_fields"] = missing

    if risky:
        return _hand_off(state, "Urgent or safety issue reported.")
    if details["needs_human"]:
        return _hand_off(
            state, f"Missing or unclear: {', '.join(missing) or 'message'}"
        )
    return state