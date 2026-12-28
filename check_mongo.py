"""Runs two cases through the workflow and saves them to MongoDB."""
from pathlib import Path

from bson import json_util

from database.mongodb import client, db, get_escalated_cases, save_case
from graph.workflow import workflow

client.admin.command("ping")
print("PASS: MongoDB connected")

good = [
    "My washing machine is making a loud noise.",
    "I live near Marathahalli Bridge.",
    "Please come tomorrow at 2 PM.",
]
cases = {
    "DEMO-001": ("C001", good),
    "DEMO-002": ("C002", good + ["There is a burning smell."]),
}

for call_id, (customer_id, transcript) in cases.items():
    result = workflow.invoke({
        "customer_id": customer_id,
        "call_response": "1",
        "transcript": transcript,
        "messages": [],
    })
    save_case(call_id, result)
    save_case(call_id, result)  # duplicate request on purpose
    print(f"PASS: saved {call_id}: {result['decision']}")

for name in ("call_transcripts", "extracted_details", "decision_logs"):
    count = db[name].count_documents({"call_id": {"$in": list(cases)}})
    print(f"{name}: {count} documents")

escalated = get_escalated_cases()
print("Escalated:", [case["call_id"] for case in escalated])

example = db.decision_logs.find_one({"call_id": "DEMO-002"})
output = Path(__file__).parent / "data" / "mongo_example.json"
output.write_text(json_util.dumps(example, indent=2), encoding="utf-8")
print("PASS: example saved to data/mongo_example.json")