# Voice AI Agent for Home Appliance Repair

A text simulation of reminder calls, built with LangGraph, LangChain,
Groq, ChromaDB, PostgreSQL, MongoDB, LangSmith and Streamlit.

## Agents
- **Calling Agent:** keypad input, no answer, invalid input, do not call.
- **Detail Agent:** Hindi and English speech to structured data.
- **Decision Agent:** confirm, cancel, reschedule, waiting list, handoff.

## Setup (Windows PowerShell)

You need Python, PostgreSQL and MongoDB running.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill in `.env`, then run:

```powershell
python -m database.mock_data      # resets demo data
python -m tests.test_scenarios    # resets data and runs eight tests
streamlit run app.py
```

## Deliverables
| Item | File |
|---|---|
| Architecture and agent flow | docs/architecture.md |
| Integration design | docs/integration_design.md |
| Test results | docs/test_results.md |
| LangSmith traces | docs/traces/ |
| JSONL examples | data/training_examples.jsonl |
| MongoDB saved document | data/mongo_example.json |
| Human handoff query | database/escalated_cases.js |
| PostgreSQL schema | database/schema.sql |
| Tomorrow's schedule query | database/tomorrow_schedule.sql |

## Limitations
- Calls are simulated; there is no telephony.
- Rescheduling supports "tomorrow" and "day after tomorrow".
- Price questions are detected using keywords.
- No-answer and invalid-input retries are not scheduled automatically.
- PostgreSQL and MongoDB writes are not one shared transaction.
- Prices are made-up demo values.