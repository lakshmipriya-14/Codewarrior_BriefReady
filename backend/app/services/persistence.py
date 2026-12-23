"""Database persistence helpers keeping ORM records and LangGraph state in sync."""

from __future__ import annotations

import copy
from typing import Any, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.models.db_models import (
    Brief,
    Conversation,
    Message,
    Project,
    Requirement,
    RequirementStatus,
)
from app.services.brief_generator import build_project_brief
from app.services.llm_service import llm_service


def get_ai_notice(ai_mode: str) -> Optional[str]:
    if ai_mode == "gemini":
        return None
    if not llm_service.is_available:
        return (
            "Guided offline discovery engine is active. "
            "Configure GEMINI_API_KEY in backend/.env to enable live Gemini AI reasoning."
        )
    return "Switched to the guided fallback engine after a temporary AI service error."


def get_project_or_404(db: Session, project_id: str) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project '{project_id}' not found.",
        )
    return project


def get_conversation_or_404(db: Session, project_id: str) -> Conversation:
    conv = (
        db.query(Conversation)
        .filter(Conversation.project_id == project_id)
        .order_by(Conversation.created_at.desc())
        .first()
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conversation for project '{project_id}' not found.",
        )
    return conv


def serialize_requirement(req: Requirement) -> dict[str, Any]:
    return {
        "id": req.id,
        "project_id": req.project_id,
        "req_key": req.req_key,
        "area": req.area,
        "title": req.title,
        "description": req.description,
        "status": req.status.value if isinstance(req.status, RequirementStatus) else str(req.status),
        "origin": req.origin,
        "source_evidence": req.source_evidence,
        "source_message_id": req.source_message_id,
        "clarification_needed": req.clarification_needed,
        "vague_terms": list(req.vague_terms or []),
        "contradiction_note": req.contradiction_note,
        "priority": req.priority,
        "created_at": req.created_at.isoformat() if req.created_at else None,
        "updated_at": req.updated_at.isoformat() if req.updated_at else None,
    }


def serialize_message(msg: Message) -> dict[str, Any]:
    return {
        "id": msg.id,
        "conversation_id": msg.conversation_id,
        "role": msg.role,
        "message_type": msg.message_type,
        "content": msg.content,
        "metadata_json": dict(msg.metadata_json or {}),
        "sequence_number": msg.sequence_number,
        "created_at": msg.created_at.isoformat() if msg.created_at else None,
    }


def sync_requirements_to_db(
    db: Session,
    project: Project,
    req_dicts: list[dict[str, Any]],
    source_message_id: Optional[str] = None,
) -> list[Requirement]:
    existing_rows = (
        db.query(Requirement).filter(Requirement.project_id == project.id).all()
    )
    by_key = {row.req_key: row for row in existing_rows}
    incoming_keys = set()

    for data in req_dicts:
        key = data.get("req_key")
        if not key:
            continue
        incoming_keys.add(key)
        raw_status = str(data.get("status", "MISSING")).upper()
        try:
            status_enum = RequirementStatus(raw_status)
        except ValueError:
            status_enum = RequirementStatus.MISSING

        if key in by_key:
            row = by_key[key]
            # Do not overwrite explicit user manual edits/rejections from AI pass
            if row.status == RequirementStatus.REJECTED:
                continue
            if row.origin == "user_manual" and row.status == RequirementStatus.CONFIRMED:
                continue
            row.area = data.get("area", row.area)
            row.title = data.get("title", row.title)
            row.description = data.get("description", row.description)
            row.status = status_enum
            row.origin = data.get("origin", row.origin)
            if data.get("source_evidence") is not None:
                row.source_evidence = data.get("source_evidence")
                if source_message_id and not row.source_message_id:
                    row.source_message_id = source_message_id
            elif status_enum in (RequirementStatus.MISSING, RequirementStatus.PENDING_CONFIRMATION):
                row.source_evidence = None
            row.clarification_needed = data.get("clarification_needed")
            row.vague_terms = list(data.get("vague_terms") or [])
            row.contradiction_note = data.get("contradiction_note")
            row.priority = data.get("priority", row.priority)
        else:
            row = Requirement(
                project_id=project.id,
                req_key=key,
                area=data.get("area", "General"),
                title=data.get("title", key.replace("_", " ").title()),
                description=data.get("description", ""),
                status=status_enum,
                origin=data.get("origin", "user"),
                source_evidence=data.get("source_evidence"),
                source_message_id=source_message_id if data.get("source_evidence") else None,
                clarification_needed=data.get("clarification_needed"),
                vague_terms=list(data.get("vague_terms") or []),
                contradiction_note=data.get("contradiction_note"),
                priority=data.get("priority", "medium"),
            )
            db.add(row)
            by_key[key] = row

    # Remove stale MISSING rows that were pruned due to skipped branches
    for key, row in list(by_key.items()):
        if key not in incoming_keys and row.status == RequirementStatus.MISSING and row.origin == "system_gap":
            db.delete(row)

    db.flush()
    return (
        db.query(Requirement)
        .filter(Requirement.project_id == project.id)
        .order_by(Requirement.created_at.asc())
        .all()
    )


def compute_requirements_summary(rows: list[Requirement]) -> dict[str, Any]:
    counts = {
        "CONFIRMED": 0,
        "UNCLEAR": 0,
        "MISSING": 0,
        "PENDING_CONFIRMATION": 0,
        "REJECTED": 0,
    }
    for r in rows:
        key = r.status.value if isinstance(r.status, RequirementStatus) else str(r.status)
        counts[key] = counts.get(key, 0) + 1
    return {
        "counts": counts,
        "items": [serialize_requirement(r) for r in rows],
    }


def compute_discovery_metrics(
    project: Project,
    conv: Conversation,
    rows: list[Requirement],
) -> dict[str, Any]:
    state = conv.state_json or {}
    skipped = set(state.get("skipped_area_keys") or [])
    areas = [a for a in (project.requirement_areas or []) if a.get("key") not in skipped]

    confirmed = sum(1 for r in rows if r.status == RequirementStatus.CONFIRMED)
    unclear = sum(1 for r in rows if r.status == RequirementStatus.UNCLEAR)
    missing = sum(1 for r in rows if r.status == RequirementStatus.MISSING)
    pending = sum(1 for r in rows if r.status == RequirementStatus.PENDING_CONFIRMATION)

    # Count UNIQUE relevant requirement areas that have been clarified (never exceeds total areas!)
    explored_area_keys: set[str] = set()
    for area in areas:
        a_key = str(area.get("key") or "")
        a_name = str(area.get("name") or "").strip().lower()
        for r in rows:
            if r.status != RequirementStatus.CONFIRMED:
                continue
            r_area = str(r.area or "").strip().lower()
            if (
                (a_key and r.req_key == f"area_{a_key}")
                or (a_key and r.req_key == a_key)
                or (a_name and r_area == a_name)
                or (a_name and r_area and (a_name in r_area or r_area in a_name))
            ):
                explored_area_keys.add(a_key or a_name)
                break

    total_areas = len(areas)
    if conv.is_complete and missing == 0 and total_areas > 0:
        areas_explored = total_areas
    else:
        areas_explored = min(len(explored_area_keys), total_areas)

    remaining_areas = max(total_areas - areas_explored, 0) if total_areas > 0 else missing
    coverage_ratio = (
        min(round((areas_explored / total_areas) * 100), 100)
        if total_areas > 0
        else (100 if conv.is_complete else 0)
    )

    if conv.is_complete:
        stage = "Ready for Review"
    elif areas_explored == 0 and conv.questions_asked_count == 0:
        stage = "Project Framing"
    elif unclear > 0:
        stage = "Clarifying Details"
    elif coverage_ratio < 50:
        stage = "Core Discovery"
    else:
        stage = "Refining Scope"

    return {
        "stage": stage,
        "areas_explored": areas_explored,
        "areas_remaining": remaining_areas,
        "confirmed_count": confirmed,
        "unclear_count": unclear,
        "pending_suggestions": pending,
        "relevant_areas_count": total_areas,
        "skipped_areas_count": len(skipped),
        "coverage_percent": coverage_ratio,
        "questions_answered": conv.questions_asked_count,
        "is_complete": conv.is_complete,
    }


def rebuild_and_save_brief(db: Session, project: Project, conv: Conversation) -> Brief:
    rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    state = conv.state_json or {}
    brief = db.query(Brief).filter(Brief.project_id == project.id).first()
    existing_content = copy.deepcopy(brief.content_json) if brief else None
    edited_fields = list(brief.user_edited_fields or []) if brief else []
    version = (brief.version if brief else 1)

    content = build_project_brief(
        project={
            "title": project.title,
            "initial_idea": project.initial_idea,
            "category": project.category,
            "domain": project.domain,
            "main_objective": project.main_objective,
            "potential_users": list(project.potential_users or []),
        },
        requirements=[serialize_requirement(r) for r in rows],
        skipped_area_keys=list(state.get("skipped_area_keys") or []),
        existing_brief=existing_content,
        user_edited_fields=edited_fields,
        version=version,
        tech_stack=copy.deepcopy(state.get("tech_stack")) if state.get("tech_stack") else None,
    )

    if brief:
        brief.content_json = content
        flag_modified(brief, "content_json")
    else:
        brief = Brief(
            project_id=project.id,
            content_json=content,
            is_finalized=False,
            version=1,
            user_edited_fields=[],
        )
        db.add(brief)
    db.flush()
    return brief


def build_state_from_db(
    db: Session,
    project: Project,
    conv: Conversation,
    action: str,
    **overrides: Any,
) -> dict[str, Any]:
    rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.sequence_number.asc())
        .all()
    )
    saved = dict(conv.state_json or {})
    brief = db.query(Brief).filter(Brief.project_id == project.id).first()

    state: dict[str, Any] = {
        "action": action,
        "project_id": project.id,
        "initial_idea": project.initial_idea,
        "project_type": saved.get("project_type", "general"),
        "title": project.title,
        "category": project.category,
        "domain": project.domain,
        "main_objective": project.main_objective,
        "potential_users": list(project.potential_users or []),
        "requirement_areas": list(project.requirement_areas or []),
        "skipped_area_keys": list(saved.get("skipped_area_keys") or []),
        "history": [serialize_message(m) for m in messages],
        "user_messages": list(saved.get("user_messages") or []),
        "answer_map": dict(saved.get("answer_map") or {}),
        "asked_question_ids": list(saved.get("asked_question_ids") or []),
        "asked_topic_keys": list(saved.get("asked_topic_keys") or []),
        "current_question": conv.current_question,
        "requirements": [serialize_requirement(r) for r in rows],
        "existing_brief": brief.content_json if brief else None,
        "user_edited_fields": list(brief.user_edited_fields or []) if brief else [],
        "brief_version": brief.version if brief else 1,
        "is_complete": conv.is_complete,
        "ai_mode": project.ai_mode,
        "help_requests_count": int(saved.get("help_requests_count") or 0),
        "alerts": [],
    }
    state.update(overrides)
    return state
