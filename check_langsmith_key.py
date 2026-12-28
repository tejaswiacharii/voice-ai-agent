"""Finds which LangSmith region accepts the key."""
import requests
from dotenv import dotenv_values

env = dotenv_values(".env", encoding="utf-8-sig")
key = (env.get("LANGSMITH_API_KEY") or "").strip()

print("Key type:", key[:8] or "MISSING")
print("Workspace ID set:", bool(env.get("LANGSMITH_WORKSPACE_ID")))

for region in ("", "eu.", "apac.", "aws.", "azure."):
    url = f"https://{region}api.smith.langchain.com"
    try:
        reply = requests.get(
            f"{url}/sessions?limit=1",
            headers={"X-API-Key": key},
            timeout=15,
        )
        print(reply.status_code, url)
    except requests.RequestException as error:
        print("ERROR", url, type(error).__name__)
