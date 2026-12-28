# Architecture

## Agent flow

```mermaid
flowchart TD
    S([Start]) --> C[Calling Agent]
    C -->|answered| D[Detail Agent]
    C -->|no answer, invalid, do not call| X[Decision Agent]
    D --> X
    X --> F[FAQ lookup: RAG]
    F -->|needs human| H[Human review]
    F -->|otherwise| E([End])
    H --> E
```

## Components

```mermaid
flowchart LR
    UI[Streamlit] --> R[Runner] --> G[LangGraph workflow]
    G --> L[Groq LLM]
    G --> V[(ChromaDB: FAQ and prices)]
    G --> P[(PostgreSQL: schedule)]
    R --> M[(MongoDB: transcripts and logs)]
    G -.-> T[LangSmith traces]
```

## Where data lives

| Database | Data | Why |
|---|---|---|
| PostgreSQL | Customers, technicians, visits, waiting list, call responses, final schedule | Fixed structure, transactions, no double booking |
| MongoDB | Transcripts, extracted JSON, decision logs | Flexible documents kept as history |