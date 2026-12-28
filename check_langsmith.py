"""Sends one successful and one escalated trace to LangSmith."""
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(
    Path(__file__).resolve().parent / ".env",
    override=True,
    encoding="utf-8-sig",
)

from langchain_core.tracers.langchain import wait_for_all_tracers
from langsmith import Client

from graph.workflow import workflow

list(Client().list_projects(limit=1))
print("PASS: LangSmith key accepted")

good = [
    "My washing machine is making a loud noise.",
    "I live near Marathahalli Bridge.",
    "Please come tomorrow at 2 PM.",
]
traces = {
    "successful-confirmation": good,
    "escalated-burning-smell": good + ["There is a burning smell."],
}

for name, transcript in traces.items():
    result = workflow.invoke(
        {"call_response": "1", "transcript": transcript, "messages": []},
        config={"run_name": name, "tags": ["assignment", name]},
    )
    print(f"Sent {name}: {result['decision']}")

wait_for_all_tracers()
print("Now open LangSmith and check project 'voice-ai-agent'.")
