"""Contextual explanation engine delegating to Gemini when available, otherwise fallback."""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.prompts.system_prompts import EXPLAIN_OPTIONS_PROMPT
from app.services import fallback_engine
from app.services.llm_service import LLMUnavailableError, llm_service

logger = logging.getLogger(__name__)


def build_explanation(
    question: dict[str, Any],
    project_context: dict[str, Any],
    depth: str = "standard",
    focus: str = "both",
    specific_term: Optional[str] = None,
) -> tuple[dict[str, Any], str]:
    """Return (explanation_payload, ai_mode). Preserves `returns_to_question`."""
    if llm_service.is_available:
        try:
            payload = {
                "project_idea": project_context.get("initial_idea"),
                "project_category": project_context.get("category"),
                "question": question,
                "requested_depth": depth,
                "focus": focus,
                "specific_term": specific_term,
            }
            data = llm_service.generate_json(
                system_prompt=EXPLAIN_OPTIONS_PROMPT,
                user_payload=payload,
                required_keys=["summary", "option_explanations", "why_it_matters"],
                temperature=0.35,
            )
            return {
                "question_id": question.get("question_id", ""),
                "topic_key": question.get("topic_key", ""),
                "summary": data["summary"],
                "option_explanations": data.get("option_explanations") or [],
                "why_it_matters": data["why_it_matters"],
                "real_world_examples": data.get("real_world_examples") or [],
                "depth": depth,
                "returns_to_question": question,
            }, "gemini"
        except LLMUnavailableError as exc:
            logger.warning("Falling back for explanation: %s", exc)

    return fallback_engine.explain_options(
        question=question,
        depth=depth,
        focus=focus,
        specific_term=specific_term,
    ), "fallback"
