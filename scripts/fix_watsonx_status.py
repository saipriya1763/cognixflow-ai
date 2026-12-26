from pathlib import Path

adapter_path = Path("backend/integrations/watsonx_adapter.py")
src = adapter_path.read_text(encoding="utf-8")

if "def get_watsonx_status" not in src:
    addition = """

def get_watsonx_status() -> dict:
    import os
    configured = bool(os.getenv("WATSONX_API_KEY") and os.getenv("WATSONX_URL"))
    return {
        "provider": "ibm-watsonx",
        "mode": "live" if configured else "local_fallback",
        "configured": configured,
    }
"""
    adapter_path.write_text(src + addition, encoding="utf-8")
