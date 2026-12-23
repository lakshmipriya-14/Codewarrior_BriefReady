"""Question engine delegating to Gemini when configured, otherwise the adaptive fallback."""

from __future__ import annotations

import logging
from typing import Any

from app.prompts.system_prompts import GENERATE_QUESTION_PROMPT
from app.services import fallback_engine
from app.services.llm_service import LLMUnavailableError, llm_service

logger = logging.getLogger(__name__)


def _ensure_help_option(question: dict[str, Any]) -> dict[str, Any]:
    options = list(question.get("options") or [])
    has_help = any(o.get("is_help_option") for o in options)
    if not has_help:
        options.append(
            {
                "id": "opt_unsure",
                "label": "Not sure. Explain the options.",
                "short_description": "See a plain-language breakdown before deciding.",
                "is_help_option": True,
            }
        )
    question["options"] = options
    question.setdefault("allow_free_text", True)
    question.setdefault("input_type", "single_choice_or_text")
    return question


def select_next_question(state: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """Return (result_dict, ai_mode). Prevents repeating already asked questions."""
    if llm_service.is_available:
        try:
            payload = {
                "initial_idea": state.get("initial_idea"),
                "project_meta": {
                    "title": state.get("title"),
                    "category": state.get("category"),
                    "domain": state.get("domain"),
                    "main_objective": state.get("main_objective"),
                },
                "asked_topic_keys": state.get("asked_topic_keys", []),
                "asked_question_ids": state.get("asked_question_ids", []),
                "skipped_area_keys": state.get("skipped_area_keys", []),
                "conversation_history": [
                    {"role": m.get("role"), "type": m.get("message_type"), "content": m.get("content")}
                    for m in state.get("history", [])[-16:]
                ],
                "requirements": state.get("requirements", []),
            }
            data = llm_service.generate_json(
                system_prompt=GENERATE_QUESTION_PROMPT,
                user_payload=payload,
                required_keys=["is_complete"],
                temperature=0.3,
            )
            if data.get("is_complete"):
                return {
                    "is_complete": True,
                    "completion_reason": data.get("completion_reason")
                    or "Core discovery areas are covered. Please review your requirements and finalize your brief.",
                    "question": None,
                }, "gemini"

            q = data.get("question")
            if isinstance(q, dict) and q.get("question_text"):
                asked_ids = set(state.get("asked_question_ids") or [])
                asked_topics = set(state.get("asked_topic_keys") or [])
                skipped = set(state.get("skipped_area_keys") or [])
                # Anti-repetition & skipped-area safety check
                if q.get("topic_key") in skipped:
                    logger.info("Gemini proposed skipped topic '%s', falling back.", q.get("topic_key"))
                elif (
                    (q.get("question_id") in asked_ids or q.get("topic_key") in asked_topics)
                    and not q.get("is_clarification")
                ):
                    logger.info("Gemini repeated topic '%s', falling back.", q.get("topic_key"))
                else:
                    return {
                        "is_complete": False,
                        "completion_reason": None,
                        "question": _ensure_help_option(q),
                    }, "gemini"
        except LLMUnavailableError as exc:
            logger.warning("Falling back for next question: %s", exc)

    res = fallback_engine.generate_next_question(state)
    if res.get("question"):
        res["question"] = _ensure_help_option(res["question"])
    return res, "fallback"
