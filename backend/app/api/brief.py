"""Project brief read, edit, finalize, and PDF export endpoints."""

from __future__ import annotations

import copy
import re

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.database import get_db
from app.models.db_models import Brief, Requirement
from app.schemas.brief import BriefFinalizeRequest, BriefRead, BriefUpdateRequest
from app.services.pdf_exporter import export_brief_pdf
from app.services.persistence import (
    get_conversation_or_404,
    get_project_or_404,
    rebuild_and_save_brief,
    serialize_requirement,
)
from app.services.tech_stack_engine import generate_tech_stack

router = APIRouter(prefix="/projects/{project_id}/brief", tags=["Brief"])


@router.get("", response_model=BriefRead)
def get_brief(project_id: str, db: Session = Depends(get_db)):
    """Fetch the live structured brief for a project."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    brief = db.query(Brief).filter(Brief.project_id == project.id).first()
    if not brief:
        brief = rebuild_and_save_brief(db, project, conv)
        db.commit()
        db.refresh(brief)
    return BriefRead.model_validate(brief)


@router.put("", response_model=BriefRead)
def update_brief(
    project_id: str,
    payload: BriefUpdateRequest,
    db: Session = Depends(get_db),
):
    """Save user edits to the structured project brief."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    brief = db.query(Brief).filter(Brief.project_id == project.id).first()
    if not brief:
        brief = rebuild_and_save_brief(db, project, conv)

    updated_content = copy.deepcopy(payload.content_json)
    # Always preserve authoritative tech stack decisions from conversation state
    authoritative_stack = (conv.state_json or {}).get("tech_stack")
    if authoritative_stack:
        updated_content["recommended_tech_stack"] = copy.deepcopy(authoritative_stack)
    brief.version += 1
    updated_content["version"] = brief.version
    brief.content_json = updated_content
    flag_modified(brief, "content_json")

    edited = set(brief.user_edited_fields or [])
    edited.update(payload.edited_fields or [])
    brief.user_edited_fields = list(edited)

    if updated_content.get("project_title"):
        project.title = str(updated_content["project_title"])[:255]

    db.commit()
    db.refresh(brief)
    return BriefRead.model_validate(brief)


@router.post("/finalize", response_model=BriefRead)
def finalize_brief(
    project_id: str,
    payload: BriefFinalizeRequest,
    db: Session = Depends(get_db),
):
    """Mark the project brief as finalized after human review."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    brief = rebuild_and_save_brief(db, project, conv)

    content = dict(brief.content_json or {})
    if payload.final_notes is not None:
        content["final_notes"] = payload.final_notes.strip()
    brief.version += 1
    content["version"] = brief.version
    brief.content_json = content
    brief.is_finalized = True
    project.status = "finalized"
    conv.is_complete = True

    db.commit()
    db.refresh(brief)
    return BriefRead.model_validate(brief)


@router.get("/export/pdf")
def export_brief_as_pdf(project_id: str, db: Session = Depends(get_db)):
    """Generate and stream the project brief as a client-ready PDF."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    state = copy.deepcopy(conv.state_json or {})
    if not state.get("tech_stack") or not state["tech_stack"].get("recommendations"):
        rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
        state["tech_stack"] = generate_tech_stack(
            {
                "title": project.title,
                "initial_idea": project.initial_idea,
                "category": project.category,
                "domain": project.domain,
                "main_objective": project.main_objective,
                "potential_users": list(project.potential_users or []),
            },
            [serialize_requirement(r) for r in rows],
            skipped_area_keys=list(state.get("skipped_area_keys") or []),
        )
        conv.state_json = state
        flag_modified(conv, "state_json")
        brief = rebuild_and_save_brief(db, project, conv)
        db.commit()
        db.refresh(brief)
    else:
        # Always synchronize latest accepted/modified/rejected tech stack statuses into the brief
        brief = rebuild_and_save_brief(db, project, conv)
        db.commit()
        db.refresh(brief)

    pdf_content = copy.deepcopy(brief.content_json or {})
    if state.get("tech_stack"):
        pdf_content["recommended_tech_stack"] = copy.deepcopy(state["tech_stack"])

    pdf_bytes = export_brief_pdf(pdf_content, is_finalized=brief.is_finalized)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", (project.title or "briefready-brief")).strip("-").lower()
    filename = f"{slug or 'briefready-brief'}-v{brief.version}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
