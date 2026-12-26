from pathlib import Path
from fastapi import FastAPI, Depends
from fastapi.responses import FileResponse
from backend.security.auth import require_bearer_token
from backend.models.database import engine, Base
from backend.api.routes import router as v1_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CognixFlow AI API",
    version="0.1.0",
    description="NexaBank Intelligent Process Automation backend",
)

app.include_router(v1_router)

@app.get("/console", include_in_schema=False)
def operator_console():
    console_path = Path(__file__).resolve().parents[2] / "frontend" / "admin-dashboard" / "index.html"
    return FileResponse(console_path)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "cognixflow-ai"}

@app.get("/api/v1/auth/verify")
def verify_auth(_token: str = Depends(require_bearer_token)):
    return {"authenticated": True}
