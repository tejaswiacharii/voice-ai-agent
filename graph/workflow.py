"""LangGraph workflow that connects the three agents and the FAQ lookup."""
import re

from langgraph.graph import END, START, StateGraph

from agents.calling_agent import calling_agent
from agents.decision_agent import decision_agent
from agents.detail_agent import detail_agent
from graph.state import AgentState
from rag.knowledge_base import answer_question

QUESTION = re.compile(
    r"\b(price|cost|charges?|how much|kitna|kitne|service timings?|"
    r"working hours)\b|कितना|कीमत|खर्च",
    re.IGNORECASE,
)


def faq_lookup(state: AgentState):
    if state.get("call_status") != "answered":
        return {}
    questions = [
        line for line in state.get("transcript", []) if QUESTION.search(line)
    ]
    if not questions:
        return {}

    question = " ".join(questions)
    try:
        result = answer_question(question)
        answer, found = result["answer"], result["found"]
    except Exception as error:
        answer, found = f"FAQ lookup failed: {error}", False

    update = {
        "faq_answer": answer,
        "messages": state.get("messages", []) + [f"FAQ: {question} -> {answer}"],
    }
    if not found:
        update["human_handoff"] = True
        update["handoff_reason"] = (
            state.get("handoff_reason")
            or "Price or FAQ answer is not in the knowledge base."
        )
    return update


def human_review(state: AgentState):
    reason = state.get("handoff_reason") or state.get("decision_reason")
    messages = state.get("messages", []) + [f"Sent to human review: {reason}"]
    return {"handoff_reason": reason, "messages": messages}


def route_after_call(state: AgentState):
    if state["call_status"] == "answered":
        return "detail_agent"
    return "decision_agent"


def route_after_faq(state: AgentState):
    if state.get("human_handoff"):
        return "human_review"
    return END


def build_workflow():
    graph = StateGraph(AgentState)

    graph.add_node("calling_agent", calling_agent)
    graph.add_node("detail_agent", detail_agent)
    graph.add_node("decision_agent", decision_agent)
    graph.add_node("faq_lookup", faq_lookup)
    graph.add_node("human_review", human_review)

    graph.add_edge(START, "calling_agent")
    graph.add_conditional_edges(
        "calling_agent", route_after_call, ["detail_agent", "decision_agent"]
    )
    graph.add_edge("detail_agent", "decision_agent")
    graph.add_edge("decision_agent", "faq_lookup")
    graph.add_conditional_edges(
        "faq_lookup", route_after_faq, ["human_review", END]
    )
    graph.add_edge("human_review", END)

    return graph.compile()


workflow = build_workflow()