import os
from dataclasses import dataclass

@dataclass
class AdapterStatus:
    configured: bool
    mode: str
    detail: str

def get_watsonx_assistant_status() -> AdapterStatus:
    url = os.getenv('WATSONX_ASSISTANT_URL', '').strip()
    key = os.getenv('WATSONX_ASSISTANT_API_KEY', '').strip()
    if url and key:
        return AdapterStatus(True, 'live_config', 'Credentials present; wire runtime v2 session API.')
    return AdapterStatus(False, 'local_fallback', 'No IBM credentials configured; using local intent router.')

def get_watsonx_orchestrate_status() -> AdapterStatus:
    url = os.getenv('WATSONX_ORCHESTRATE_URL', '').strip()
    key = os.getenv('WATSONX_ORCHESTRATE_API_KEY', '').strip()
    if url and key:
        return AdapterStatus(True, 'live_config', 'Credentials present; import ibm/openapi/nexabank-api.json.')
    return AdapterStatus(False, 'local_fallback', 'No IBM Orchestrate credentials configured.')


def get_watsonx_status() -> dict:
    import os
    configured = bool(os.getenv("WATSONX_API_KEY") and os.getenv("WATSONX_URL"))
    return {
        "provider": "ibm-watsonx",
        "mode": "live" if configured else "local_fallback",
        "configured": configured,
    }
