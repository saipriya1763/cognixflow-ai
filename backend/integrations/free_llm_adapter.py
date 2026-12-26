import os
from typing import Dict, Any
import httpx


def get_free_llm_status() -> Dict[str, Any]:
    if os.getenv("GROQ_API_KEY"):
        return {"provider": "groq", "mode": "live"}
    if os.getenv("GEMINI_API_KEY"):
        return {"provider": "gemini", "mode": "live"}
    return {"provider": "none", "mode": "local_fallback"}


async def generate_reply(prompt: str, context: str = "") -> Dict[str, Any]:
    """Generate a reply using a free-tier LLM API (Groq or Gemini), or local fallback."""
    system_prompt = (
        "You are a helpful banking operations assistant. Answer concisely using the "
        "provided policy context. Do not invent policy rules."
    )
    user_content = f"Context:\n{context}\n\nQuestion:\n{prompt}" if context else prompt

    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}"},
                json={
                    "model": os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                    "temperature": 0.2,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "provider": "groq",
                "mode": "live",
                "reply": data["choices"][0]["message"]["content"],
            }

    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                url,
                json={
                    "contents": [
                        {"parts": [{"text": f"{system_prompt}\n\n{user_content}"}]}
                    ]
                },
            )
            resp.raise_for_status()
            data = resp.json()
            reply = data["candidates"][0]["content"]["parts"][0]["text"]
            return {"provider": "gemini", "mode": "live", "reply": reply}

    return {
        "provider": "none",
        "mode": "local_fallback",
        "reply": f"[local_fallback] Policy context matched for: {prompt}",
    }
