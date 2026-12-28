from typing import Any, Dict, List, Optional, TypedDict


class AgentState(TypedDict, total=False):
    customer_id: str
    customer_name: str
    use_database: bool

    # Calling agent
    call_response: str
    call_status: str
    call_attempts: int
    intent: str

    # Detail agent
    transcript: List[str]
    customer_details: Dict[str, Any]
    missing_fields: List[str]

    # Decision agent
    decision: str
    decision_reason: str
    assigned_technician: Optional[str]
    assigned_slot: Optional[str]

    # FAQ lookup
    faq_answer: str

    # Workflow control
    human_handoff: bool
    handoff_reason: str
    messages: List[str]