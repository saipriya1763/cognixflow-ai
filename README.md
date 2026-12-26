# CognixFlow AI — NexaBank Intelligent Process Automation

FastAPI-based banking automation backend with SQLite persistence, idempotent dispute handling, human-in-the-loop (HITL) approval gates, policy search over `knowledge-base/nexabank-policies.md`, an exported OpenAPI contract, and a dark-mode operator console.

## Architecture

- **API Layer (`backend/api/main.py`, `backend/api/routes.py`):** Bearer-authenticated REST endpoints, audit logging, OpenAPI generation, and `/console` static serving.
- **Persistence (`backend/models/entities.py`):** SQLAlchemy models including `Customer`, `Transaction`, `Dispute`, `DisputeIdempotency`, `Ticket`, `Approval`, and `AuditLog`.
- **Policy RAG (`knowledge-base/nexabank-policies.md`):** Keyword/term retrieval via `GET /api/v1/knowledge/search`.
- **Integrations (`backend/integrations/watsonx_adapter.py`):** Adapter status helpers (`AdapterStatus`, `get_watsonx_assistant_status`, `get_watsonx_orchestrate_status`, `get_watsonx_status`) reporting `local_fallback` until IBM credentials are configured.
- **Operator UI (`frontend/admin-dashboard/index.html`):** Dark-mode `#0a0f1c` console mounted at `/console` for live metrics and audit log inspection.
- **Contract & CI (`ibm/openapi/nexabank-api.json`, `.github/workflows/ci.yml`):** Exported OpenAPI specification and automated `pytest` runs on GitHub Actions.

## Key Endpoints

- `GET /health` — Service liveness check.
- `GET /console` — Dark-mode operator console.
- `POST /api/v1/chat/message` — Conversational routing and audit logging.
- `POST /api/v1/disputes` — Idempotent dispute creation via `Idempotency-Key` (persisted in `dispute_idempotency`).
- `POST /api/v1/cards/block-request` — Queues a `BLOCK_CARD` approval item.
- `POST /api/v1/approvals/{approval_id}/decision` — Finalizes `PENDING` approvals; returns `409 Conflict` on repeat decisions.
- `GET /api/v1/knowledge/search?q=...` — Searches NexaBank policy rules.
- `GET /api/v1/analytics/summary` & `GET /api/v1/audit-logs` — Operational metrics and trail.
- `GET /api/v1/integrations/watsonx/status` — Reports IBM watsonx configuration/fallback posture.

## Local Setup & Verification

```powershell
# 1. Configure environment (keep .env out of git)
Copy-Item .env.example .env  # or ensure API_BEARER_TOKEN is set locally

# 2. Run test suite
.\.venv\Scripts\python.exe -m pytest -v

# 3. Start local server
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --reload --host 127.0.0.1 --port 8000
## Live Demo & Free-Tier LLM Adapter

- **Live API Docs (Swagger UI):** https://<YOUR_RENDER_URL>/docs
- **Architecture:** Isolates external AI vendor integration behind a pluggable adapter interface. `backend/integrations/watsonx_adapter.py` defines the enterprise contract (defaulting to `local_fallback` when paid credentials are unset), while `backend/integrations/free_llm_adapter.py` connects to a free-tier LLM provider (Groq / Google AI Studio) via environment variables for live inference.
- **Note:** Hosted on Render's free tier; the first request after inactivity may take ~50 seconds to wake up.
