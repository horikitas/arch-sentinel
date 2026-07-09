# arch-sentinel
Multi-Agent Architecture Review Platform

arch-sentinel/
├── backend/
│   ├── agents/
│   │   ├── design_agent.py
│   │   ├── security_agent.py
│   │   ├── cost_agent.py
│   │   └── orchestrator.py
│   │
│   ├── prompts/
│   ├── models/
│   ├── services/
│   └── main.py
│
├── frontend/
│
├── examples/
│   ├── microservice.md
│   ├── ecommerce.md
│   └── banking.md
│
├── docs/
│
└── README.md


```mermaid
flowchart LR
    API[FastAPI endpoint] --> ORCH[Orchestrator graph]
    ORCH --> SEC[Security agent]
    ORCH --> COST[Cost agent]
    ORCH --> DES[Design agent]
    ORCH --> AVAIL[Availability agent]
    ORCH --> RESL[Resiliency Agent]
    SEC --> AGG[Aggregator node]
    COST --> AGG
    DES --> AGG
    AVAIL --> AGG
    RESL --> AGG
    AGG --> RESP[Combined review response]
```

State — shared object passed between nodes (diagram text, context, each agent's results).
Nodes — each agent is one node; it reads state, runs its logic, writes back findings.
Edges — define order: fan-out to agents in parallel, then fan-in to an aggregator.
Aggregator — merges findings, computes an overall score, builds the final summary.


## Key Libraries Used
LangGraph - Orchestrates parallel agents + aggregation results from each agent.
LangChain - Powers LLM reasoning inside each specialist agent

## LLM setup (optional)

The security agent uses LangChain + OpenAI when credentials are configured.
Without an API key, it falls back to rule-based checks.

```bash
cp .env.example .env
# add your OPENAI_API_KEY to .env
```

## Project Run
uv sync
uv run uvicorn app.main:app --reload
