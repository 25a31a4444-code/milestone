"""ONE shared LLM API client used across the entire MILESTONE platform.

Honesty policy:
- When no API key is configured, `get_llm_status()` clearly reports `configured=False`
  and `generate_response()` returns `None` so callers render an explicitly labelled
  `local_structured` response derived strictly from real DB / ML / agent outputs.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def get_llm_status() -> Dict[str, Any]:
    settings = get_settings()
    provider = settings.active_llm_provider
    if provider == "none":
        return {
            "configured": False,
            "provider": "none",
            "mode": "local_structured",
            "model": None,
            "message": (
                "No LLM API key configured (set GEMINI_API_KEY or OPENAI_API_KEY in .env). "
                "MILESTONE is running in transparent Local Structured Mode powered by scikit-learn ML and the 6-agent orchestrator."
            ),
        }
    return {
        "configured": True,
        "provider": provider,
        "mode": f"llm_{provider}",
        "model": settings.active_llm_model,
        "message": f"Connected via shared {provider} provider ({settings.active_llm_model}).",
    }


async def generate_with_llm(
    system_prompt: str,
    user_prompt: str,
    history: List[Dict[str, str]] | None = None,
) -> Optional[Dict[str, str]]:
    settings = get_settings()
    provider = settings.active_llm_provider
    if provider == "none":
        return None

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            if provider == "gemini":
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
                contents: List[Dict[str, Any]] = []
                for msg in (history or [])[-6:]:
                    role = "user" if msg["role"] == "user" else "model"
                    contents.append({"role": role, "parts": [{"text": msg["content"]}]})
                contents.append({"role": "user", "parts": [{"text": user_prompt}]})
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.4, "maxOutputTokens": 900},
                }
                resp = await client.post(url, params={"key": settings.GEMINI_API_KEY}, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    text = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "")
                        .strip()
                    )
                    if text:
                        return {"text": text, "mode": "llm_gemini"}
                logger.warning("Gemini API returned HTTP %s", resp.status_code)
                return None

            if provider == "openai_compatible":
                url = settings.OPENAI_BASE_URL.rstrip("/") + "/chat/completions"
                messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
                for msg in (history or [])[-6:]:
                    messages.append({"role": msg["role"], "content": msg["content"]})
                messages.append({"role": "user", "content": user_prompt})
                resp = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={
                        "model": settings.OPENAI_MODEL,
                        "messages": messages,
                        "temperature": 0.4,
                        "max_tokens": 900,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    text = (
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("content", "")
                        .strip()
                    )
                    if text:
                        return {"text": text, "mode": "llm_openai_compatible"}
                logger.warning("OpenAI-compatible API returned HTTP %s", resp.status_code)
                return None
    except Exception as exc:
        logger.warning("Shared LLM call failed (%s); falling back to structured mode.", exc)
        return None
    return None
