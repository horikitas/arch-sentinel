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

The review agents use LangChain + OpenAI when credentials are configured.
Without an API key, they fall back to rule-based checks.

Image parsing and the optional LLM diagram validator also require `OPENAI_API_KEY`
for the vision-LLM path. Without an API key, uploaded images are parsed with
**local OCR** (`rapidocr-onnxruntime`) instead.

```bash
cp .env.example .env
# add your OPENAI_API_KEY to .env
# optional: USE_LLM_VALIDATOR=true
```

## Validation gate

Before specialist agents run, every review request goes through:

1. **Image parsing** (if `diagram_image_base64` is provided) — vision LLM extracts architecture text
2. **Rule-based validator** (always) — checks for architecture keywords, relationships, and rejects code-like input
3. **LLM validator** (optional) — set `use_llm_validator: true` on the request, or `USE_LLM_VALIDATOR=true` in `.env`

Invalid diagrams return HTTP `422` and specialist LLMs are not called.

## Project Run

```bash
uv sync
uv run uvicorn app.main:app --reload
```

Open the UI at `http://localhost:8000`.

The API also runs at `http://localhost:8000`. Interactive OpenAPI documentation is available at `http://localhost:8000/docs`.

## UI

The frontend at `/` lets you:

- paste architecture diagram text
- upload a diagram image
- choose review type (`full`, `design`, `security`, `cost`)
- choose review depth (`basic`, `standard`, `deep`)
- optionally enable the LLM diagram validator
- view scores and findings returned by the API

## API examples

### Home

```bash
curl http://localhost:8000/api/
```

### Health check

```bash
curl http://localhost:8000/health/
```

### Review API status

```bash
curl http://localhost:8000/api/v1/reviews/
```

### Design review

```bash
curl -X POST http://localhost:8000/api/v1/reviews/design \
  -H "Content-Type: application/json" \
  -d '{
    "diagram_text": "Client -> API Gateway -> Order Service -> PostgreSQL",
    "context": "Public e-commerce API with traffic spikes during sales.",
    "review_depth": "standard"
  }'
```

### Cost review

```bash
curl -X POST http://localhost:8000/api/v1/reviews/cost \
  -H "Content-Type: application/json" \
  -d '{
    "diagram_text": "Client -> API Gateway -> Order Service -> PostgreSQL",
    "context": "The service runs continuously but traffic varies throughout the day.",
    "review_depth": "standard"
  }'
```

### Security review

```bash
curl -X POST http://localhost:8000/api/v1/reviews/security \
  -H "Content-Type: application/json" \
  -d '{
    "diagram_text": "Internet -> API Gateway -> Order Service -> PostgreSQL",
    "context": "The API processes customer and payment information.",
    "review_depth": "standard"
  }'
```

### Full architecture review

Runs validation first, then the design, security, cost, availability, and resiliency agents through the LangGraph orchestrator.

```bash
curl -X POST http://localhost:8000/api/v1/reviews/full \
  -H "Content-Type: application/json" \
  -d '{
    "diagram_text": "Client -> API Gateway -> Auth Service -> Order Service -> PostgreSQL. Order Service calls Payment Service synchronously.",
    "context": "Public e-commerce checkout API with high traffic during sales.",
    "review_depth": "standard",
    "use_llm_validator": false
  }'
```

### Reject non-architecture input

```bash
curl -X POST http://localhost:8000/api/v1/reviews/full \
  -H "Content-Type: application/json" \
  -d '{
    "diagram_text": "def hello(): print(\"world\")",
    "review_depth": "basic"
  }'
```

### Review with optional LLM validator

```bash
curl -X POST http://localhost:8000/api/v1/reviews/full \
  -H "Content-Type: application/json" \
  -d '{
    "diagram_text": "Client -> API Gateway -> Order Service -> PostgreSQL",
    "context": "Checkout flow",
    "review_depth": "standard",
    "use_llm_validator": true
  }'
```

### Review from a diagram image (base64)

```bash
# Encode a local PNG/JPEG first:
# IMAGE_B64=$(base64 -w0 architecture.png)

curl -X POST http://localhost:8000/api/v1/reviews/full \
  -H "Content-Type: application/json" \
  -d "{
    \"diagram_image_base64\": \"${IMAGE_B64}\",
    \"diagram_image_media_type\": \"image/png\",
    \"context\": \"Public e-commerce checkout API\",
    \"review_depth\": \"standard\",
    \"use_llm_validator\": true
  }"
```

You can also send both `diagram_text` and `diagram_image_base64`; the image extraction is appended to the text.

Valid `review_depth` values are `basic`, `standard`, and `deep`.
