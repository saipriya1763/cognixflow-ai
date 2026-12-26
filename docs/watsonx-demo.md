# watsonx Orchestrate & Assistant Demo - CognixFlow AI

This folder packages the live **CognixFlow AI** FastAPI backend (`https://cognixflow-ai.onrender.com/docs`) for enterprise integration with **IBM watsonx Orchestrate** and **watsonx Assistant**.

## Option A: watsonx Orchestrate (OpenAPI Skill Import)
1. Open **watsonx Orchestrate** -> **Skills** -> **Add skill** -> **From a file**.
2. Upload `integrations/watsonx/openapi-skill.json` (exported from `https://cognixflow-ai.onrender.com/openapi.json`).
3. Confirm the imported operations (`POST /api/v1/chat/message`, `POST /api/v1/disputes`, `POST /api/v1/cards/block-request`).
4. Add your Bearer token under **Connection** settings and run a test prompt.

## Option B: watsonx Assistant (Action & Webhook Mapping)
1. Open **watsonx Assistant** -> **Actions** -> **New action**.
2. Map the intents and slots defined in `integrations/watsonx/assistant-actions.json` to `POST /api/v1/disputes` and `POST /api/v1/cards/block-request`.
3. Call the live webhook URL (`https://cognixflow-ai.onrender.com`) and verify the JSON response.

## 3-Line Methodology Summary
Built a FastAPI banking operations backend featuring idempotent dispute handling and HITL approval conflict locking (`409 Conflict`). Isolated LLM logic behind a pluggable adapter (`watsonx_adapter.py` with `local_fallback` + `free_llm_adapter.py` on Groq) and packaged its OpenAPI 3.1 contract for watsonx Orchestrate/Assistant import. Verified with `pytest` (6/6 passing) and deployed live on Render.
