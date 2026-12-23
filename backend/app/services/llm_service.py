"""Google Gemini API wrapper using the official google-genai SDK with structured JSON validation."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

from app.config import get_settings
from app.prompts.system_prompts import REPAIR_JSON_PROMPT

logger = logging.getLogger(__name__)


class LLMUnavailableError(RuntimeError):
    """Raised when Gemini is not configured or fails after retries."""


class LLMService:
    """Thin, safe client around Google Gemini (`google-genai`)."""

    def __init__(self) -> None:
        self._client = None
        self._configured_key: Optional[str] = None

    @property
    def is_available(self) -> bool:
        settings = get_settings()
        if not settings.is_gemini_configured:
            return False
        try:
            from google import genai  # noqa: F401
        except ImportError:
            return False
        return True

    def _get_client(self):
        settings = get_settings()
        if not settings.is_gemini_configured:
            raise LLMUnavailableError("Gemini API key is not configured.")
        from google import genai

        if self._client is None or self._configured_key != settings.gemini_api_key:
            self._client = genai.Client(api_key=settings.gemini_api_key)
            self._configured_key = settings.gemini_api_key
        return self._client

    @staticmethod
    def _extract_json(raw_text: str) -> dict[str, Any]:
        if not raw_text:
            raise ValueError("Empty LLM response.")
        text = raw_text.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text)
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
            raise ValueError("Expected JSON object at root.")
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end > start:
                parsed = json.loads(text[start : end + 1])
                if isinstance(parsed, dict):
                    return parsed
            raise

    def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
        required_keys: Optional[list[str]] = None,
        temperature: float = 0.25,
        max_attempts: int = 2,
    ) -> dict[str, Any]:
        """Call Gemini expecting a validated JSON object. Retries once with a repair prompt."""
        if not self.is_available:
            raise LLMUnavailableError("Gemini API is unavailable or key is not set.")

        from google.genai import types

        settings = get_settings()
        client = self._get_client()
        serialized = json.dumps(user_payload, ensure_ascii=False, indent=2)
        last_error: Optional[Exception] = None

        prompt = serialized
        for attempt in range(max_attempts):
            try:
                config = types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                    response_mime_type="application/json",
                )
                response = client.models.generate_content(
                    model=settings.gemini_model,
                    contents=prompt,
                    config=config,
                )
                raw = getattr(response, "text", "") or ""
                data = self._extract_json(raw)
                if required_keys:
                    missing = [k for k in required_keys if k not in data]
                    if missing:
                        raise ValueError(f"Missing required JSON keys: {missing}")
                return data
            except Exception as exc:
                last_error = exc
                logger.warning("Gemini JSON call attempt %d failed: %s", attempt + 1, exc)
                prompt = (
                    f"{REPAIR_JSON_PROMPT}\n\nValidation error: {exc}\n\n"
                    f"Original input:\n{serialized}"
                )

        raise LLMUnavailableError(f"Gemini returned invalid output or failed: {last_error}")


llm_service = LLMService()
