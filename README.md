# CognixFlow AI

Enterprise banking operations backend built with **FastAPI**, **SQLAlchemy**, and a pluggable LLM adapter architecture—designed for idempotent dispute workflows, human-in-the-loop (HITL) approval locking, and **IBM watsonx Orchestrate / Assistant** interoperability.

- **Live API Docs (Swagger UI):** https://cognixflow-ai.onrender.com/docs
- **Health Check:** https://cognixflow-ai.onrender.com/health
- **OpenAPI 3.1 Spec:** https://cognixflow-ai.onrender.com/openapi.json

> Hosted on Render's free tier; the first request after inactivity may take ~50 seconds to wake up.

---

## Methodology (3-Line Summary)

Built a FastAPI banking operations backend featuring idempotent dispute handling and HITL approval conflict locking (`409 Conflict`). Isolated LLM logic behind a pluggable adapter (`watsonx_adapter.py` with `local_fallback` + `free_llm_adapter.py` on Groq) and packaged its OpenAPI 3.1 contract for watsonx Orchestrate/Assistant import. Verified with `pytest` (6/6 passing) and deployed live on Render across 15 REST endpoints.

---

## Key Features & API Surface (15 Live Routes)

### Core Workflows & Case Management
- `POST /api/v1/chat/message` — Process banking chat requests via the pluggable LLM adapter
- `GET /api/v1/customers/{customer_id}` — Retrieve customer profile details
- `GET /api/v1/transactions/{txn_id}` — Look up transaction records
- `POST /api/v1/disputes` — Create idempotent transaction disputes
- `POST /api/v1/cards/block-request` — Submit card block requests with HITL escalation
- `POST /api/v1/tickets` & `GET /api/v1/tickets/{ticket_id}` — Create and track support tickets

### HITL Governance & Observability
- `GET /api/v1/approvals` — List pending human-in-the-loop approval items
- `POST /api/v1/approvals/{approval_id}/decision` — Approve/reject with `409 Conflict` locking on duplicate reviews
- `GET /api/v1/audit-logs` — Inspect operation audit trails
- `GET /api/v1/analytics/summary` — Operational summary metrics
- `GET /health` — Service health probe

### Retrieval, Auth & Integration
- `GET /api/v1/knowledge/search` — Knowledge base search endpoint
- `GET /api/v1/integrations/watsonx/status` — Active LLM adapter and watsonx readiness status
- `GET /api/v1/auth/verify` — Bearer token verification

---

## Pluggable LLM Adapter & watsonx Demo

External AI vendor logic is decoupled behind a clean adapter interface:
- **`backend/integrations/watsonx_adapter.py`** defines the enterprise contract and gracefully defaults to `local_fallback` when paid IBM Cloud credentials are unset.
- **`backend/integrations/free_llm_adapter.py`** connects to a free-tier LLM provider (Groq) via `GROQ_API_KEY` for live inference.

### watsonx Orchestrate & Assistant Integration Package
- **`integrations/watsonx/openapi-skill.json`** — Live OpenAPI 3.1 spec (all 15 routes) ready for **watsonx Orchestrate** skill import.
- **`integrations/watsonx/assistant-actions.json`** — Action/slot mappings for **watsonx Assistant** (`create_dispute`, `block_card`).
- **`docs/watsonx-demo.md`** — Step-by-step import and webhook guide.

---

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic, Uvicorn
- **Testing & Spec:** Pytest (6/6 passing), OpenAPI 3.1, Swagger UI
- **AI / Integration:** Groq (free-tier LLM), IBM watsonx contract (`local_fallback`), OpenAPI skill packaging
- **Deployment:** Render (`render.yaml`)

---

## Local Setup

```bash
git clone [https://github.com/saipriya1763/cognixflow-ai.git](https://github.com/saipriya1763/cognixflow-ai.git)
cd cognixflow-ai
python -m venv .venv
source .venv/bin/activate  # On Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
uvicorn backend.api.main:app --reload
