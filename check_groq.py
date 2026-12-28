"""Checks the Groq API key, the model, and structured output."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from groq import AuthenticationError, Groq
from langchain_groq import ChatGroq
from pydantic import BaseModel

ENV_FILE = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_FILE, override=True, encoding="utf-8-sig")

# Keep tracing off until we fix LangSmith in a later stage.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"


class RepairCheck(BaseModel):
    appliance: str
    problem: str


def main() -> None:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()

    if not api_key.startswith("gsk_"):
        sys.exit("FAIL: GROQ_API_KEY is missing or wrong in .env")

    try:
        available = [m.id for m in Groq(api_key=api_key).models.list().data]
    except AuthenticationError:
        sys.exit("FAIL: Groq rejected the key. Create a new one.")

    print("PASS: API key accepted")

    if model not in available:
        print("Available models:", *sorted(available), sep="\n  ")
        sys.exit(f"FAIL: model '{model}' is not available")

    print(f"PASS: model available: {model}")

    llm = ChatGroq(model=model, api_key=api_key, temperature=0)
    structured_llm = llm.with_structured_output(RepairCheck, method="json_schema")
    result = structured_llm.invoke(
        "Extract the appliance and problem: My fridge is not cooling."
    )

    print("PASS: structured output:", result.model_dump())


if __name__ == "__main__":
    main()