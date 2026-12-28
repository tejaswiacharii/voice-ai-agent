"""Checks one known answer, one unknown answer and the human handoff."""
from graph.workflow import workflow
from rag.knowledge_base import answer_question

known = answer_question("How much is a washing machine drain pump replacement?")
ok = known["found"] and "1200" in known["answer"].replace(",", "")
print("PASS" if ok else "FAIL", "known:", known["answer"])

unknown = answer_question("How much is a chimney motor replacement?")
print("PASS" if not unknown["found"] else "FAIL", "unknown:", unknown["answer"])

result = workflow.invoke({
    "call_response": "1",
    "transcript": [
        "My chimney is not working.",
        "I live near City Hospital.",
        "Please come tomorrow at 2 PM.",
        "How much will a chimney motor replacement cost?",
    ],
    "messages": [],
})
ok = result.get("human_handoff", False)
print("PASS" if ok else "FAIL", "handoff:", result.get("handoff_reason"))
print("     decision:", result["decision"])