"""Stores transcripts, extracted details and decision logs in MongoDB."""
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(ENV_FILE, override=True, encoding="utf-8-sig")

client = MongoClient(
    os.getenv("MONGO_URI", "mongodb://localhost:27017"),
    serverSelectionTimeoutMS=5000,
)
db = client[os.getenv("MONGO_DB", "voice_ai")]


def save_case(call_id, state):
    """Saving the same call_id again updates it, so there are no duplicates."""
    records = {
        "call_transcripts": {
            "call_response": state.get("call_response"),
            "call_status": state.get("call_status"),
            "transcript": state.get("transcript", []),
        },
        "extracted_details": {
            "details": state.get("customer_details", {}),
            "missing_fields": state.get("missing_fields", []),
        },
        "decision_logs": {
            "intent": state.get("intent"),
            "decision": state.get("decision"),
            "reason": state.get("decision_reason"),
            "human_handoff": state.get("human_handoff", False),
            "handoff_reason": state.get("handoff_reason"),
            "messages": state.get("messages", []),
        },
    }
    now = datetime.now(timezone.utc)

    for name, data in records.items():
        db[name].create_index("call_id", unique=True)
        db[name].update_one(
            {"call_id": call_id},
            {
                "$set": {
                    **data,
                    "customer_id": state.get("customer_id"),
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )


def get_escalated_cases():
    """Returns the cases that need human review, newest first."""
    cursor = db.decision_logs.find({"human_handoff": True}, {"_id": 0})
    return list(cursor.sort("updated_at", -1))