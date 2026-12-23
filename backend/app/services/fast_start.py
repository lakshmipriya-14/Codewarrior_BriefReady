"""Fast single-pass project startup service reducing initialization from 4 LLM calls to 1."""

from __future__ import annotations

import logging
from typing import Any, Generator

from sqlalchemy.orm import Session

from app.models.db_models import Conversation, Message, Project
from app.prompts.system_prompts import FAST_START_DISCOVERY_PROMPT
from app.schemas.project import ProjectRead
from app.services import fallback_engine
from app.services.llm_service import LLMUnavailableError, llm_service
from app.services.persistence import (
    compute_discovery_metrics,
    compute_requirements_summary,
    get_ai_notice,
    rebuild_and_save_brief,
    serialize_message,
    sync_requirements_to_db,
)
from app.services.question_engine import _ensure_help_option
from app.services.requirement_analyzer import merge_requirements

logger = logging.getLogger(__name__)


def _run_fast_start_analysis(idea: str) -> tuple[dict[str, Any], str]:
    """Generate understanding + candidate areas + first question in ONE Gemini call (or instant fallback)."""
    ptype = fallback_engine._classify_project_type(idea)

    if llm_service.is_available:
        try:
            data = llm_service.generate_json(
                system_prompt=FAST_START_DISCOVERY_PROMPT,
                user_payload={"initial_idea": idea},
                required_keys=["title", "category", "domain", "main_objective", "areas", "first_question"],
                temperature=0.2,
                max_attempts=1,  # Keep startup snappy; fall back cleanly on malformed output
            )
            areas = [a for a in (data.get("areas") or []) if isinstance(a, dict) and a.get("key")]
            first_q = data.get("first_question")
            if areas and isinstance(first_q, dict) and first_q.get("question_text"):
                return {
                    "title": data["title"],
                    "category": data["category"],
                    "domain": data["domain"],
                    "main_objective": data["main_objective"],
                    "potential_users": list(data.get("potential_users") or []),
                    "understanding_summary": data.get("summary_message")
                    or f"I understand you are building a {data['category']} in the {data['domain']} domain. These areas are topics to explore, not confirmed features yet.",
                    "project_type": ptype,
                    "areas": areas,
                    "first_question": _ensure_help_option(first_q),
                }, "gemini"
        except LLMUnavailableError as exc:
            logger.warning("Fast start falling back to guided engine: %s", exc)

    fb_meta = fallback_engine.understand_project(idea)
    fb_areas = fallback_engine.identify_requirement_areas(fb_meta["project_type"])
    fb_q_res = fallback_engine.generate_next_question(
        {
            "initial_idea": idea,
            "project_type": fb_meta["project_type"],
            "requirement_areas": fb_areas,
            "requirements": [],
            "asked_question_ids": [],
            "asked_topic_keys": [],
            "skipped_area_keys": [],
        }
    )
    first_q = fb_q_res.get("question")
    if first_q:
        first_q = _ensure_help_option(first_q)
    return {
        "title": fb_meta["title"],
        "category": fb_meta["category"],
        "domain": fb_meta["domain"],
        "main_objective": fb_meta["main_objective"],
        "potential_users": fb_meta["potential_users"],
        "understanding_summary": fb_meta["summary_message"],
        "project_type": fb_meta["project_type"],
        "areas": fb_areas,
        "first_question": first_q,
    }, "fallback"


def _seed_initial_requirements(idea: str, ptype: str, areas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fast deterministic initial seed (MISSING areas + vague initial phrase + 1 PENDING suggestion).

    Runs in <1ms without blocking the user behind a full LLM requirement-analysis pass before Question 1.
    """
    raw = fallback_engine.analyze_requirements(
        {
            "initial_idea": idea,
            "project_type": ptype,
            "requirement_areas": areas,
            "requirements": [],
            "skipped_area_keys": [],
        },
        latest_answer=None,
    )
    return merge_requirements([], raw, [idea])


def _persist_started_project(
    db: Session,
    idea: str,
    result: dict[str, Any],
    ai_mode: str,
) -> dict[str, Any]:
    """Persist project, conversation, messages, seeded areas, and initial brief in one DB transaction."""
    project = Project(
        title=result.get("title", "Untitled Project"),
        initial_idea=idea,
        category=result.get("category", "To be confirmed"),
        domain=result.get("domain", "To be confirmed"),
        main_objective=result.get("main_objective", idea),
        potential_users=list(result.get("potential_users") or []),
        requirement_areas=list(result.get("areas") or []),
        status="discovering",
        ai_mode=ai_mode,
    )
    db.add(project)
    db.flush()

    first_q = result.get("first_question")
    conv = Conversation(
        project_id=project.id,
        state_json={
            "project_type": result.get("project_type", "general"),
            "skipped_area_keys": [],
            "asked_question_ids": [],
            "asked_topic_keys": [],
            "answer_map": {},
            "user_messages": [],
            "help_requests_count": 0,
        },
        current_question=first_q,
        questions_asked_count=0,
        is_complete=first_q is None,
    )
    db.add(conv)
    db.flush()

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        message_type="idea",
        content=idea,
        metadata_json={},
        sequence_number=1,
    )
    db.add(user_msg)
    db.flush()

    ai_understanding = Message(
        conversation_id=conv.id,
        role="ai",
        message_type="understanding",
        content=result.get("understanding_summary")
        or "I analyzed your idea and identified key areas to explore.",
        metadata_json={
            "category": project.category,
            "domain": project.domain,
            "potential_users": project.potential_users,
            "requirement_areas": project.requirement_areas,
        },
        sequence_number=2,
    )
    db.add(ai_understanding)

    if first_q:
        db.add(
            Message(
                conversation_id=conv.id,
                role="ai",
                message_type="question",
                content=first_q.get("question_text", ""),
                metadata_json={"question": first_q},
                sequence_number=3,
            )
        )

    seeded_reqs = _seed_initial_requirements(
        idea=idea,
        ptype=result.get("project_type", "general"),
        areas=result.get("areas") or [],
    )
    rows = sync_requirements_to_db(db, project, seeded_reqs, source_message_id=user_msg.id)
    brief = rebuild_and_save_brief(db, project, conv)

    db.commit()
    db.refresh(project)
    db.refresh(conv)
    db.refresh(brief)

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.sequence_number.asc())
        .all()
    )

    return {
        "project": ProjectRead.model_validate(project).model_dump(mode="json"),
        "conversation_id": conv.id,
        "messages": [serialize_message(m) for m in messages],
        "current_question": conv.current_question,
        "discovery_metrics": compute_discovery_metrics(project, conv, rows),
        "requirements_summary": compute_requirements_summary(rows),
        "brief": brief.content_json,
        "ai_mode": ai_mode,
        "ai_notice": get_ai_notice(ai_mode),
    }


def start_project_fast(db: Session, idea: str) -> dict[str, Any]:
    """Synchronous fast-start helper used by POST /api/projects."""
    result, ai_mode = _run_fast_start_analysis(idea)
    return _persist_started_project(db, idea, result, ai_mode)


def stream_project_start(db: Session, idea: str) -> Generator[dict[str, Any], None, None]:
    """Yield truthful real-time stage events as each startup step genuinely completes."""
    yield {
        "event": "stage",
        "stage": "understanding",
        "status": "active",
        "message": "Understanding your project idea...",
    }

    result, ai_mode = _run_fast_start_analysis(idea)

    yield {
        "event": "stage",
        "stage": "understanding",
        "status": "done",
        "message": f"Identified {result.get('category', 'project')} concept.",
        "preview": {
            "title": result.get("title"),
            "category": result.get("category"),
            "domain": result.get("domain"),
        },
    }
    yield {
        "event": "stage",
        "stage": "areas",
        "status": "done",
        "message": f"Identified {len(result.get('areas') or [])} relevant requirement areas.",
    }
    yield {
        "event": "stage",
        "stage": "questions",
        "status": "done",
        "message": "Prepared your first contextual question.",
    }
    yield {
        "event": "stage",
        "stage": "session",
        "status": "active",
        "message": "Organizing your discovery session...",
    }

    payload = _persist_started_project(db, idea, result, ai_mode)

    yield {
        "event": "stage",
        "stage": "session",
        "status": "done",
        "message": "Your discovery workspace is ready.",
    }
    yield {
        "event": "complete",
        "data": payload,
    }
