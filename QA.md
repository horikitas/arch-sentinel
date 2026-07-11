# Arch Sentinel — Design Q&A

Common questions about why this project is structured the way it is, and how the agentic pieces fit together.

---

## Why LangChain?

**LangChain** is used *inside* specialist agents for LLM calls, not for orchestration.

Reasons it fits this project:

- **Prompt + model composition** — each agent builds a small chain like `prompt | model.with_structured_output(...)`.
- **Structured outputs** — findings are forced into Pydantic schemas (`DesignFinding`, per-agent LLM output models), which is better than free-form text for merging and scoring.
- **Provider flexibility** — today we use OpenAI via `langchain-openai`; swapping providers later does not require rewriting agent business logic.
- **Clear separation** — LangChain = “how one agent talks to an LLM”; LangGraph = “how many agents collaborate”.

What LangChain is *not* doing here: routing, parallel fan-out, or result aggregation. That is LangGraph’s job.

---

## Why LangGraph?

**LangGraph** owns the multi-agent workflow for `/api/v1/reviews/full`.

Reasons:

- **Explicit graph** — nodes (agents + aggregator) and edges (fan-out / fan-in) make the control flow visible and debuggable.
- **Shared state** — `ReviewState` carries the request, per-agent results, validation metadata, and the final response.
- **Parallelism** — `Send` fans out to selected agents; results merge via an `Annotated` reducer.
- **Conditional depth** — `review_depth` chooses which agents run (`basic` vs `standard`/`deep`) without changing agent internals.
- **Learning goal match** — this project is meant to teach agentic orchestration; LangGraph is purpose-built for that.

A single giant prompt could “review everything,” but it would be harder to specialize prompts, fail partially, scale agents independently, or explain which concern produced which finding.

---

## Why a different agent per concern?

We use specialist agents: **design**, **security**, **cost**, **availability**, **resiliency**.

| Benefit | Why it matters |
|--------|----------------|
| Focused prompts | Security asks auth/encryption questions; cost asks about caching/autoscaling |
| Independent failure | One agent can fall back to rules without breaking the whole review |
| Clear attribution | Findings keep a category/agent identity in the aggregated response |
| Easier iteration | Improve one domain without rewriting the orchestrator |
| Parallel execution | Independent reviews can run concurrently in LangGraph |

Trade-off: more files and more LLM calls on a full review. That is intentional for learning orchestration and for producing more targeted findings.

Shared interface keeps this manageable:

```text
agent.review(DesignReviewRequest) -> DesignReviewResponse
```

---

## Why not one mega-agent?

A single agent reviewing security + cost + resiliency in one shot tends to:

- blur priorities (security findings diluted by cost chatter)
- make prompts long and brittle
- make partial failure expensive (whole call fails)
- hide which reasoning path produced a finding

Specialists + aggregator is the multi-agent pattern this project is practicing.

---

## How do we reduce hallucinations?

LLMs invent plausible architecture issues (“missing WAF”, “no DR plan”) even when the diagram never suggested those topics. Arch Sentinel treats hallucination control as a **layered defense**, not a single prompt trick.

Hallucinations cannot be eliminated completely. The goal is to make invented claims:

- **rarer** (less chance to invent in the first place)
- **detectable** (easier to spot when they do appear)
- **less trusted by default** (especially for CRITICAL severity)

### Already in place

#### 1. Validation gate before specialist LLMs

Specialist agents never see junk input.

- **Rule-based validator** checks for architecture keywords, component relationships (`->`, “calls”, etc.), and rejects code-like / clearly non-architecture text.
- **Optional LLM validator** can add a semantic “is this high-level architecture?” check.
- Failures return HTTP **`422`** and stop the pipeline.

Why this reduces hallucinations: if you ask five security/cost agents to review a poem or a random screenshot OCR dump, they will *confidently invent* findings. Keeping bad inputs out removes a large class of nonsense reviews.

Limit: a diagram can be “valid architecture text” and still be underspecified; agents may still over-infer from sparse input.

#### 2. Structured output (schema-bound responses)

Each LLM agent uses LangChain `with_structured_output(...)` against Pydantic models such as:

- `summary: str`
- `findings: list[DesignFinding]` with fixed fields (`severity`, `category`, `issue`, `impact`, `recommendation`)

Why this helps:

- The model cannot return unconstrained prose that is hard to validate or merge.
- Severity is constrained to `LOW | MEDIUM | HIGH | CRITICAL`.
- Aggregation stays deterministic because every agent returns the same shape.

Limit: structured output prevents *format* hallucinations more than *content* hallucinations. A model can still invent a well-formed false finding.

#### 3. Low temperature (`temperature=0`)

Configured in `app/services/llm.py`.

Why this helps: lower temperature reduces creative / random phrasing and makes repeated runs more consistent for the same diagram.

Limit: temperature `0` does not guarantee truthfulness. A model can still deterministically invent the same wrong finding every time.

#### 4. Prompt constraints (grounding instructions)

Each specialist prompt includes rules such as:

- analyze only the provided diagram/context
- return concrete findings supported by that input
- do **not** invent issues for areas that look fine / are not implied

Why this helps: it biases the model toward omission over fabrication (“if unsure, don’t invent”).

Limit: prompt instructions are soft constraints. Models often still “helpfully” fill gaps, especially on sparse diagrams.

#### 5. Rule-based fallback inside each agent

If the LLM path is unavailable or throws, agents fall back to keyword/heuristic checks (e.g. missing auth keywords → security finding).

Why this helps for hallucination control:

- Heuristics only fire on explicit textual signals, so they invent less freely than an LLM.
- Logs show whether `LLM` or `rule-based` path ran, which helps debugging false positives.

Limit: rules can be shallow (false positives/negatives), but they are explainable and reproducible.

#### 6. Mechanical aggregation (no second free-form LLM rewrite)

The LangGraph aggregator:

- merges findings
- sorts by severity
- dedupes recommendations
- averages scores

It does **not** ask another LLM to “rewrite a nicer final narrative from all agent output.”

Why this helps: a second summarizer LLM is a common hallucination amplifier — it can invent consensus that no specialist actually reported. Keeping aggregation mechanical preserves attribution and avoids that rewrite risk.

#### 7. Scoped specialist prompts (indirect but important)

Security only looks for security themes; cost only for cost themes.

Why this helps: a single mega-prompt often fabricates cross-domain issues to look thorough. Narrow roles reduce “kitchen sink” inventiveness and make unsupported claims easier to challenge (“why is the cost agent talking about TLS?”).

#### 8. Shared finding model + severity vocabulary

All agents emit the same `DesignFinding` contract.

Why this helps: UI/API consumers can sort/filter by severity and category instead of trusting a free-form story. That supports human review of risky claims.

### Practical failure modes still possible today

Even with the above, the system can still:

- Infer missing components that were simply omitted from a high-level sketch
- Over-rank severity (calling something CRITICAL without strong evidence)
- Treat OCR noise as architecture signals
- Repeat similar findings across agents (overlap, not always hallucination)

So treat output as a **first-pass review assistant**, not an authoritative architecture audit.

### Good next hardening steps (more detail)

#### 1. Require an `evidence` field on every finding

Extend `DesignFinding` with something like:

```text
evidence: str  # short quote or paraphrase from diagram_text/context
```

Prompt rule: “If you cannot point to evidence in the input, do not emit the finding.”

This turns many hallucinations into schema violations or empty-evidence rejects.

#### 2. Post-filter unsupported findings

After the LLM returns findings, run a deterministic check:

- tokenize/normalize diagram + context
- drop findings whose `evidence` has weak/no overlap with the source text
- optionally down-rank findings with only weak overlap

This is one of the highest-ROI anti-hallucination upgrades because it is code-enforced, not prompt-only.

#### 3. Cap findings per agent

e.g. max 3–5 findings.

Why: models often pad with low-value invented issues to look comprehensive. Hard caps reduce padding pressure.

#### 4. Hybrid “rules propose, LLM explains”

Flow:

1. Rule engine extracts candidate issues from explicit signals
2. LLM may only elaborate/rank those candidates
3. Optionally allow LLM to propose extras, but mark them `unverified` until evidence passes

This sharply reduces open-ended invention.

#### 5. Separate “observation” vs “recommendation”

Force the model to first state what it *saw*, then what it *recommends*.

Hallucinations often appear when models jump straight to recommendations without anchoring on observations.

#### 6. Human-in-the-loop for CRITICAL

UI/API can flag CRITICAL findings as “needs confirmation.”

For learning demos this is optional; for any serious use it should be default.

#### 7. Evaluation set / regression checks

Keep a small suite of known architectures with expected finding categories.

When prompts change, compare outputs for:

- new unsupported findings
- missing expected findings
- severity drift

This does not stop hallucinations in one run, but prevents prompt edits from making them worse unnoticed.

### Mental model

```text
Prevent bad inputs     → validation gate
Constrain output shape → structured schemas
Reduce creativity      → temperature 0 + narrow prompts
Prefer grounded claims → prompt rules (+ future evidence/filter)
Fail closed / explainably → rule-based fallback
Don’t re-hallucinate   → mechanical aggregation
```

---

## Why validate before calling specialist agents?

Calling five LLMs on a poem, a code snippet, or a random screenshot wastes money and produces nonsense findings.

The pipeline is:

```text
text and/or image
  → image parse (vision LLM or local OCR)
  → rule-based architecture validator (always)
  → optional LLM validator
  → only then specialist agents
```

This is a classic agentic pattern: **gatekeeping / routing before expensive tools**.

---

## Why both rule-based and LLM validators?

| Validator | Pros | Cons |
|-----------|------|------|
| Rule-based | Free, fast, deterministic, no API key | Can miss nuanced diagrams / reject unusual wording |
| LLM | Better semantic judgment | Cost, latency, can itself be wrong |

Rule-based runs first. LLM validator is optional (`use_llm_validator` / `USE_LLM_VALIDATOR`). If rules fail, we skip the LLM validator and specialists entirely.

---

## Can we parse images without an LLM?

Yes.

1. **Preferred when API key exists:** vision LLM extracts a structured architecture description
2. **Fallback / no key:** local OCR via `rapidocr-onnxruntime` + Pillow

OCR is weaker on complex box/arrow diagrams, so combining image + pasted `diagram_text` is often best.

---

## Why FastAPI + a simple UI?

- FastAPI gives typed request/response models that match Pydantic schemas used by agents
- A static UI at `/` makes demos easy without a separate frontend stack
- The same JSON APIs remain curl/OpenAPI friendly for learning and automation

---

## Why keep rule-based fallbacks in every agent?

So the system remains usable for learning/demo without an API key, and so LLM outages degrade gracefully instead of failing the whole review.

Pattern in each specialist:

```text
if LLM chain available:
  try LLM
  except -> rule-based
else:
  rule-based
```

Logs explicitly say whether the LLM path or rule-based path ran.

---

## Should every agent use a different model?

Not by default.

Today all agents share one model via `get_chat_model()` / `OPENAI_MODEL`.

Differentiation comes from **prompts and schemas**, not model choice.

Use different models later only when there is a concrete need (e.g. stronger model for security, cheaper model for cost). Premature per-agent model sprawl adds cost and operational complexity.

---

## What does `review_depth` mean?

It controls *which agents run*, not how verbose the LLM is:

- `basic` → design + security
- `standard` / `deep` → all specialists (today)

`deep` is reserved for future heavier checkers (e.g. data-flow / scalability modules) without changing the API shape.

---

## How does orchestration actually work?

For a full review:

1. API prepares/validates input
2. LangGraph fans out to selected agent nodes in parallel (`Send`)
3. Each agent writes into `agent_results`
4. Aggregator merges findings, dedupes recommendations, computes overall score
5. Response includes per-agent results + combined findings

Mental model:

```text
API → validate → LangGraph(fan-out agents → aggregate) → response
```

---

## What are the main trade-offs of this design?

| Choice | Upside | Downside |
|--------|--------|----------|
| Multi-agent | Specialized, parallel, attributable | More calls, more code |
| LangGraph | Clear orchestration | Extra abstraction vs plain Python loops |
| Structured LLM output | Machine-mergeable findings | Schema must be maintained |
| Validation gate | Saves cost, reduces junk | Strict rules may reject unusual but valid diagrams |
| OCR fallback | Works offline / without API key | Noisy text extraction on complex diagrams |

---

## What would you improve next?

1. Evidence-backed findings + post-validation against source text
2. Multipart image upload endpoint (in addition to base64)
3. Persist review history (DB) and compare revisions of a diagram
4. Make `deep` actually add more agents/checkers
5. Streaming progress in the UI as each agent finishes
6. Evaluation set of example architectures with expected findings (regression for prompts)

---

## Short answers

**Q: Why LangGraph over a for-loop?**  
A: For this size, a for-loop could work. LangGraph pays off as soon as you need parallel fan-out, shared state reducers, conditional routing, retries, or richer agent workflows. We use it deliberately to learn that pattern.

**Q: Why LangChain if you already have LangGraph?**  
A: Different jobs. LangChain helps call LLMs with prompts/structured output. LangGraph coordinates multiple steps/agents.

**Q: How do you know an agent finding is real?**  
A: Today: validation gate + structured schema + prompt constraints + rule fallback. Next: require evidence and filter unsupported claims.

**Q: What happens if OpenAI is down?**  
A: Image parsing falls back to OCR; agents fall back to rule-based reviews; optional LLM validator is skipped.

**Q: Is this production-ready architecture review?**  
A: It is a learning / demo platform. Useful for structured first-pass reviews, not a replacement for human architecture review—especially for security-critical systems.
