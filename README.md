# CognixFlow AI

Enterprise Intelligent Service & Process Automation Platform (synthetic **NexaBank** banking workflows).

## Current Status
- FastAPI backend with Bearer auth, SQLAlchemy models, seed data, audit logs, and approval queue.
- OpenAPI 3 specification exported to ibm/openapi/nexabank-api.json for watsonx Orchestrate tool import.
- Integration adapters in backend/integrations/watsonx_adapter.py (explicitly report local_fallback until IBM credentials are configured).

## Quick Start (PowerShell)
1. .\.venv\Scripts\python.exe -m backend.services.seed
2. .\.venv\Scripts\python.exe -m pytest -v
3. .\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --reload --host 127.0.0.1 --port 8000
