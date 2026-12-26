"""Minimal Gemini REST client. Every failure becomes AIError."""
import json

import httpx2

from app.core.config import get_settings


class AIError(Exception):
    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


def generate_json(instruction: str, data: dict, timeout: float = 10) -> object:
    """Send untrusted `data` as JSON, separate from the instruction, and parse a JSON reply."""
    settings = get_settings()
    if not settings.gemini_api_key:
        raise AIError("GEMINI_API_KEY is not set", retryable=False)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    body = {
        "system_instruction": {"parts": [{"text": instruction}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps(data)}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    try:
        response = httpx2.post(url, json=body, timeout=timeout,
                               headers={"x-goog-api-key": settings.gemini_api_key})
    except httpx2.HTTPError as error:
        raise AIError(f"network error: {type(error).__name__}")
    if response.status_code != 200:
        code = response.status_code
        raise AIError(f"Gemini returned {code}", retryable=code == 429 or code >= 500)
    try:
        parts = response.json()["candidates"][0]["content"]["parts"]
        return json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))
    except (KeyError, IndexError, TypeError, ValueError):
        raise AIError("unusable response")
