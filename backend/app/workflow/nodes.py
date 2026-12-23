"""LangGraph logical nodes for BriefReady's adaptive requirement discovery."""

from __future__ import annotations

import logging
from typing import Any

from app.prompts.system_prompts import (
    ANALYZE_REQUIREMENTS_PROMPT,
    IDENTIFY_AREAS_PROMPT,
    INTERPRET_RESPONSE_PROMPT,
    UNDERSTAND_PROJECT_PROMPT,
)
from app.services import fallback_engine
from app.services.brief_generator import build_project_brief
from app.services.explanation_engine import build_explanation
from app.services.llm_service import LLMUnavailableError, llm_service
from app.services.question_engine import select_next_question
from app.services.requirement_analyzer import (
    detect_contradictions,
    detect_vague_terms,
    is_uncertainty_response,
    merge_requirements,
)
from app.workflow.state import DiscoveryState

logger = logging.getLogger(__name__)


def understand_project_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 1: Analyze the user's initial project idea."""
    idea = state.get("initial_idea", "").strip()
    ai_mode = "fallback"

    if llm_service.is_available:
        try:
            data = llm_service.generate_json(
                system_prompt=UNDERSTAND_PROJECT_PROMPT,
                user_payload={"initial_idea": idea},
                required_keys=["title", "category", "domain", "main_objective", "potential_users"],
                temperature=0.2,
            )
            ai_mode = "gemini"
            return {
                "title": data["title"],
                "category": data["category"],
                "domain": data["domain"],
                "main_objective": data["main_objective"],
                "potential_users": list(data.get("potential_users") or []),
                "understanding_summary": data.get("summary_message")
                or f"I understand you are building a {data['category']} in the {data['domain']} domain.",
                "project_type": fallback_engine._classify_project_type(idea),
                "ai_mode": ai_mode,
            }
        except LLMUnavailableError as exc:
            logger.warning("Understand project falling back: %s", exc)

    fb = fallback_engine.understand_project(idea)
    return {
        "title": fb["title"],
        "category": fb["category"],
        "domain": fb["domain"],
        "main_objective": fb["main_objective"],
        "potential_users": fb["potential_users"],
        "understanding_summary": fb["summary_message"],
        "project_type": fb["project_type"],
        "ai_mode": ai_mode,
    }


def identify_requirement_areas_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 2: Identify candidate discovery areas (never confirmed features)."""
    ai_mode = state.get("ai_mode", "fallback")

    if llm_service.is_available:
        try:
            data = llm_service.generate_json(
                system_prompt=IDENTIFY_AREAS_PROMPT,
                user_payload={
                    "initial_idea": state.get("initial_idea"),
                    "category": state.get("category"),
                    "domain": state.get("domain"),
                    "main_objective": state.get("main_objective"),
                },
                required_keys=["areas"],
                temperature=0.2,
            )
            areas = [a for a in (data.get("areas") or []) if isinstance(a, dict) and a.get("key")]
            if areas:
                return {"requirement_areas": areas, "ai_mode": "gemini"}
        except LLMUnavailableError as exc:
            logger.warning("Identify areas falling back: %s", exc)

    ptype = state.get("project_type") or "general"
    return {
        "requirement_areas": fallback_engine.identify_requirement_areas(ptype),
        "ai_mode": ai_mode if ai_mode == "gemini" else "fallback",
    }


def interpret_user_response_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 3: Interpret the latest answer for uncertainty, vagueness, contradictions, and branching."""
    answer_text = (state.get("latest_answer") or "").strip()
    selected_id = state.get("selected_option_id")
    active_q = state.get("current_question")
    help_count = int(state.get("help_requests_count") or 0)
    alerts: list[dict[str, Any]] = []

    # Fast deterministic check for explicit help option click
    if is_uncertainty_response(answer_text, selected_id):
        depth = "detailed" if help_count >= 1 else "standard"
        return {
            "interpretation": {
                "needs_explanation": True,
                "explanation_depth": depth,
                "explanation_focus": "both",
                "specific_term": None,
                "is_vague": False,
                "vague_terms": [],
                "clarification_question_hint": None,
                "detected_contradiction": None,
                "interpreted_decision": "User requested an explanation before deciding.",
                "skip_area_keys": [],
                "unlock_area_keys": [],
            },
            "explanation_depth": depth,
            "explanation_focus": "both",
            "help_requests_count": help_count + 1,
            "alerts": alerts,
        }

    # Always run deterministic vague-term and contradiction checks as guardrails
    # (Skip vague-term flagging only when the user selected one of the app's own structured option buttons)
    is_curated_option = bool(
        selected_id
        and active_q
        and any(
            o.get("id") == selected_id and not o.get("is_help_option")
            for o in (active_q.get("options") or [])
        )
    )
    det_vague = [] if is_curated_option else detect_vague_terms(answer_text)
    prior_answers = [m.get("content", "") for m in state.get("user_messages", [])]
    det_contradiction = detect_contradictions(
        answer_text, prior_answers, state.get("requirements", [])
    )

    interp: dict[str, Any]
    ai_mode = state.get("ai_mode", "fallback")

    if llm_service.is_available:
        try:
            data = llm_service.generate_json(
                system_prompt=INTERPRET_RESPONSE_PROMPT,
                user_payload={
                    "initial_idea": state.get("initial_idea"),
                    "active_question": active_q,
                    "latest_answer": answer_text,
                    "previous_user_answers": prior_answers[-10:],
                    "current_requirements": [
                        {"req_key": r.get("req_key"), "title": r.get("title"), "status": r.get("status"), "source_evidence": r.get("source_evidence")}
                        for r in state.get("requirements", [])
                    ],
                    "requirement_areas": [a.get("key") for a in state.get("requirement_areas", [])],
                },
                required_keys=["needs_explanation", "is_vague"],
                temperature=0.15,
            )
            interp = data
            ai_mode = "gemini"
        except LLMUnavailableError as exc:
            logger.warning("Interpret response falling back: %s", exc)
            interp = fallback_engine.interpret_response(answer_text, selected_id, active_q, dict(state))
    else:
        interp = fallback_engine.interpret_response(answer_text, selected_id, active_q, dict(state))

    # Merge deterministic safety checks so vague terms & contradictions are never missed
    merged_vague = list(dict.fromkeys([*(interp.get("vague_terms") or []), *[v["term"] for v in det_vague]]))
    if merged_vague:
        interp["is_vague"] = True
        interp["vague_terms"] = merged_vague
        if not interp.get("clarification_question_hint") and det_vague:
            interp["clarification_question_hint"] = det_vague[0]["clarification"]
        alerts.append(
            {
                "type": "vague_term",
                "title": "Clarification Needed",
                "message": f"Detected vague phrasing ({', '.join(merged_vague)}). We will ask for a measurable target.",
            }
        )

    if det_contradiction and not interp.get("detected_contradiction"):
        interp["detected_contradiction"] = det_contradiction
    if interp.get("detected_contradiction"):
        alerts.append(
            {
                "type": "contradiction",
                "title": "Possible Contradiction Detected",
                "message": interp["detected_contradiction"],
            }
        )

    # Apply deterministic branch skips for e-commerce purchase model
    topic = (active_q or {}).get("topic_key")
    lower = answer_text.lower()
    skip_keys = list(interp.get("skip_area_keys") or [])
    if topic == "purchase_model":
        if any(k in lower for k in ["contact", "seller", "enquiry", "inquiry"]) and "both" not in lower:
            for k in ["shopping_cart", "payment", "delivery", "order_management"]:
                if k not in skip_keys:
                    skip_keys.append(k)
        elif any(k in lower for k in ["direct", "website"]) and "both" not in lower:
            if "seller_enquiry" not in skip_keys:
                skip_keys.append("seller_enquiry")
    interp["skip_area_keys"] = skip_keys

    # Record answer in answer_map and user_messages for context
    answer_map = dict(state.get("answer_map") or {})
    if topic:
        answer_map[topic] = answer_text
    user_messages = list(state.get("user_messages") or [])
    user_messages.append({"content": answer_text, "topic_key": topic})

    updated_skipped = list(dict.fromkeys([*(state.get("skipped_area_keys") or []), *skip_keys]))
    for u_key in interp.get("unlock_area_keys") or []:
        if u_key in updated_skipped:
            updated_skipped.remove(u_key)

    return {
        "interpretation": interp,
        "answer_map": answer_map,
        "user_messages": user_messages,
        "skipped_area_keys": updated_skipped,
        "alerts": alerts,
        "ai_mode": ai_mode,
        "explanation": None,
    }


def explain_options_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 4: Provide plain-language contextual explanations and return to the same question."""
    active_q = state.get("current_question")
    if not active_q:
        return {"explanation": None}

    help_count = int(state.get("help_requests_count") or 0)
    requested_depth = state.get("explanation_depth") or ("detailed" if help_count >= 2 else "standard")
    focus = state.get("explanation_focus") or "both"
    specific_term = state.get("specific_term")

    explanation, ai_mode = build_explanation(
        question=active_q,
        project_context={
            "initial_idea": state.get("initial_idea"),
            "category": state.get("category"),
        },
        depth=requested_depth,
        focus=focus,
        specific_term=specific_term,
    )
    return {
        "explanation": explanation,
        "help_requests_count": help_count + 1,
        "ai_mode": ai_mode if ai_mode == "gemini" else state.get("ai_mode", "fallback"),
    }


def analyze_requirements_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 5: Extract evidence-linked requirements under the four strict classifications."""
    existing = list(state.get("requirements") or [])
    user_corpus = [state.get("initial_idea", "")] + [
        m.get("content", "") for m in state.get("user_messages", [])
    ]
    latest_answer = state.get("latest_answer")
    if latest_answer and latest_answer not in user_corpus:
        user_corpus.append(latest_answer)

    interp = state.get("interpretation") or {}
    active_q = state.get("current_question")
    incoming: list[dict[str, Any]] = []
    ai_mode = state.get("ai_mode", "fallback")

    if llm_service.is_available:
        try:
            data = llm_service.generate_json(
                system_prompt=ANALYZE_REQUIREMENTS_PROMPT,
                user_payload={
                    "initial_idea": state.get("initial_idea"),
                    "category": state.get("category"),
                    "requirement_areas": state.get("requirement_areas", []),
                    "skipped_area_keys": state.get("skipped_area_keys", []),
                    "active_question": active_q,
                    "latest_answer": latest_answer,
                    "interpretation": interp,
                    "existing_requirements": existing,
                    "user_corpus": user_corpus[-15:],
                },
                required_keys=["requirements"],
                temperature=0.15,
            )
            incoming = list(data.get("requirements") or [])
            ai_mode = "gemini"
        except LLMUnavailableError as exc:
            logger.warning("Analyze requirements falling back: %s", exc)
            incoming = fallback_engine.analyze_requirements(
                dict(state), latest_answer=latest_answer, active_question=active_q, interpretation=interp
            )
    else:
        incoming = fallback_engine.analyze_requirements(
            dict(state), latest_answer=latest_answer, active_question=active_q, interpretation=interp
        )

    # Always merge safely (verifies verbatim evidence & prevents AI suggestions becoming CONFIRMED)
    merged = merge_requirements(existing, incoming, user_corpus)

    # Ensure deterministic vague-term or contradiction status on latest answer if LLM missed it
    if latest_answer and (interp.get("is_vague") or interp.get("detected_contradiction")):
        topic_key = (active_q or {}).get("topic_key") or "general_input"
        target_key = f"area_{topic_key}"
        for r in merged:
            if r.get("req_key") in (target_key, topic_key):
                r["status"] = "UNCLEAR"
                if interp.get("vague_terms"):
                    r["vague_terms"] = list(dict.fromkeys([*(r.get("vague_terms") or []), *interp["vague_terms"]]))
                if interp.get("detected_contradiction"):
                    r["contradiction_note"] = interp["detected_contradiction"]
                if not r.get("clarification_needed"):
                    r["clarification_needed"] = (
                        interp.get("detected_contradiction")
                        or interp.get("clarification_question_hint")
                    )

    # Prune MISSING gaps belonging to newly skipped areas
    skipped = set(state.get("skipped_area_keys") or [])
    cleaned = [
        r for r in merged
        if not (r.get("status") == "MISSING" and r.get("req_key", "").replace("area_", "") in skipped)
    ]

    return {"requirements": cleaned, "ai_mode": ai_mode}


def update_conversation_state_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 6: Update asked question/topic trackers and skip flags cleanly."""
    asked_ids = list(state.get("asked_question_ids") or [])
    asked_topics = list(state.get("asked_topic_keys") or [])
    active_q = state.get("current_question")
    action = state.get("action")

    # Only mark the question as answered/asked after an actual substantive answer (not explanation request)
    interp = state.get("interpretation") or {}
    if action == "answer" and active_q and not interp.get("needs_explanation"):
        q_id = active_q.get("question_id")
        topic = active_q.get("topic_key")
        if q_id and q_id not in asked_ids:
            asked_ids.append(q_id)
        if topic and topic not in asked_topics:
            asked_topics.append(topic)

    return {
        "asked_question_ids": asked_ids,
        "asked_topic_keys": asked_topics,
    }


def generate_next_question_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 7: Select the single most relevant next question based on full state."""
    result, ai_mode = select_next_question(dict(state))
    next_q = result.get("question")
    return {
        "current_question": next_q,
        "is_complete": bool(result.get("is_complete")),
        "completion_reason": result.get("completion_reason"),
        "ai_mode": ai_mode if ai_mode == "gemini" else state.get("ai_mode", "fallback"),
    }


def generate_project_brief_node(state: DiscoveryState) -> dict[str, Any]:
    """Node 8: Rebuild the structured brief reflecting latest verified requirements."""
    brief = build_project_brief(
        project={
            "title": state.get("title"),
            "category": state.get("category"),
            "domain": state.get("domain"),
            "main_objective": state.get("main_objective"),
            "potential_users": state.get("potential_users") or [],
        },
        requirements=list(state.get("requirements") or []),
        skipped_area_keys=list(state.get("skipped_area_keys") or []),
        existing_brief=state.get("existing_brief"),
        user_edited_fields=list(state.get("user_edited_fields") or []),
        version=int(state.get("brief_version") or 1),
    )
    return {"brief": brief}
