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


## Project Run
uv sync
uv run uvicorn app.main:app --reload
