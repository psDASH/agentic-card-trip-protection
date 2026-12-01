# Enterprise Agentic AI Credit Card Trip Interruption & Benefit Adjudication System

A portfolio-ready reference implementation for a Fortune 500 banking institution. The system evaluates cardholder trip-interruption and travel-benefit claims with grounded policy reasoning, deterministic backend tools, structured workflow state, and explicit human approval gates for payout exceptions.

## Architecture

```mermaid
flowchart LR
    H[Claims Handler] --> UI[Operations Dashboard]
    UI --> API[FastAPI Claim API]
    API --> ORCH[Multi-Agent Workflow Orchestrator]
    ORCH --> CTX[Policy & Benefit Context Layer]
    ORCH --> TOOLS[Deterministic Domain Tools]
    TOOLS --> DB[(Claim State & Audit Store)]
    ORCH --> GATE{Payout exception?}
    GATE -- No --> DEC[Structured adjudication]
    GATE -- Yes --> HITL[Human-in-the-Loop approval gate]
    HITL --> DEC
    DEC --> DB
    DB --> UI
```

## Enterprise controls

- Multi-agent workflow orchestration with durable claim state and visible execution steps.
- Policy-rule grounding through versioned benefit wording, rule tables, glossary, and reference data.
- Deterministic tool calling for claim lookup, policy retrieval, evidence checks, calculations, and decision recording.
- Human-in-the-Loop escalation gates for payout exceptions, ambiguous evidence, and non-standard outcomes.
- PII-safe handling: sample identities are synthetic, secrets are environment-backed, and logs should contain claim references rather than raw sensitive fields.
- Structured audit trails capturing inputs, tool calls, policy references, reasoning steps, decisions, approvals, and timestamps.

## Repository layout

- `backend/` — claim API, persistence, seed workflow, and backend tests.
- `agent/` — policy-grounded adjudication agent and domain tools.
- `context/` — policy wording, benefit rules, data dictionary, and reference facts.
- `data/` — synthetic policies, claims, customers, and benefit plans.

## Local setup

Requirements: Python 3.12+ and `uv`.

```bash
cp .env.example .env
# Set OPENROUTER_API_KEY only if running the live agent.
uv sync
uv run uvicorn backend.main:app --reload
```

The API runs on `http://127.0.0.1:8000`. In a second terminal, launch `uv run python gradio_app.py` for the Gradio console. To seed synthetic claim data:

```bash
uv run python -m backend.seed
```

Run backend checks with `uv run pytest`. Live-agent execution requires an OpenRouter key; the default `openrouter/free` router selects an available free model; unit and UI tests use deterministic fixtures and do not require one.

## Sample claim adjudication walkthrough

1. A cardholder submits a claim for a covered trip interruption with itinerary, incident, and expense evidence.
2. The orchestrator loads the policy version and benefit rules, then calls deterministic tools to verify coverage, timing, exclusions, and eligible expense limits.
3. The agent records each tool call and policy reference in the audit trail and proposes an outcome with a calculated amount.
4. Claims within policy bounds are returned as a structured decision. An exception, missing evidence, or payout above the configured threshold pauses the workflow at the HITL gate.
5. A claims handler reviews the evidence and either approves, sends back for more information, or rejects the proposed payout. The final decision and approver identity remain auditable.

This repository is a reference architecture, not a production underwriting or payments system. Integrate enterprise identity, encryption, retention controls, model governance, and payment services before deployment.

## How to use

### 1. Start the local services

```bash
cp .env.example .env
# Add OPENROUTER_API_KEY only for live-agent runs.
uv sync
uv run python -m backend.seed
uv run uvicorn backend.main:app --reload
```

Open the Gradio URL printed by the Python process. The FastAPI service is available at `http://127.0.0.1:8000`; its OpenAPI definition is at `/docs`.

### 2. Review a claim

Use the queue view to select a synthetic claim. The claim workspace shows the policy context, evidence, agent steps, calculated benefit, and current decision state. Start an adjudication to run the workflow, then inspect each deterministic tool call and policy reference.

### 3. Handle an exception

When the proposed payout exceeds the configured threshold or evidence is ambiguous, the workflow pauses for human review. Use the sign-off controls to approve, send the claim back for more information, or reject the proposed outcome. The resulting action is written to the audit trail.

### 4. Use the Python Gradio console

With the API running, launch the Python-only operations UI in a second terminal:

```bash
uv run python gradio_app.py
```

Open the local Gradio URL, refresh the queue, load a claim, run adjudication, and inspect the audit steps. Claims held for payout exceptions can be approved with a handler ID.
If a test fails or you want to try again, use `Restart selected claim` to reset one claim, or `Reset demo data` to restore the entire synthetic queue. Errors are shown with a recovery suggestion in the UI.

### 5. Run the test suite

```bash
uv run pytest
```

The automated tests use synthetic fixtures. A provider key is not required for unit and API tests.
