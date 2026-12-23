"""REST API endpoints for dynamic project technology stack recommendations."""

from __future__ import annotations

import copy

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.database import get_db
from app.models.db_models import Requirement
from app.schemas.tech_stack import TechRecommendationUpdateRequest
from app.services.persistence import (
    get_conversation_or_404,
    get_project_or_404,
    rebuild_and_save_brief,
    serialize_requirement,
)
from app.services.tech_stack_engine import generate_tech_stack

router = APIRouter(prefix="/projects/{project_id}/tech-stack", tags=["Tech Stack"])


def _project_dict(project) -> dict:
    return {
        "title": project.title,
        "initial_idea": project.initial_idea,
        "category": project.category,
        "domain": project.domain,
        "main_objective": project.main_objective,
        "potential_users": list(project.potential_users or []),
    }


@router.get("")
def get_project_tech_stack(project_id: str, db: Session = Depends(get_db)):
    """Retrieve (or lazily generate) dynamic technology recommendations for the user's project."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    state = dict(conv.state_json or {})
    existing = state.get("tech_stack")

    if not existing or not existing.get("recommendations"):
        rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
        existing = generate_tech_stack(
            _project_dict(project),
            [serialize_requirement(r) for r in rows],
            skipped_area_keys=list(state.get("skipped_area_keys") or []),
            existing_stack=existing,
        )
        state = copy.deepcopy(state)
        state["tech_stack"] = copy.deepcopy(existing)
        conv.state_json = state
        flag_modified(conv, "state_json")
        rebuild_and_save_brief(db, project, conv)
        db.commit()

    return existing


@router.post("/generate")
def regenerate_project_tech_stack(project_id: str, db: Session = Depends(get_db)):
    """Re-evaluate recommendations based on latest confirmed requirements, preserving user decisions."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    state = copy.deepcopy(conv.state_json or {})
    rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()

    updated = generate_tech_stack(
        _project_dict(project),
        [serialize_requirement(r) for r in rows],
        skipped_area_keys=list(state.get("skipped_area_keys") or []),
        existing_stack=state.get("tech_stack"),
    )
    state["tech_stack"] = copy.deepcopy(updated)
    conv.state_json = state
    flag_modified(conv, "state_json")
    rebuild_and_save_brief(db, project, conv)
    db.commit()
    return updated


@router.patch("/{rec_id}")
def update_tech_recommendation(
    project_id: str,
    rec_id: str,
    payload: TechRecommendationUpdateRequest,
    db: Session = Depends(get_db),
):
    """Accept, reject, or modify a single technology recommendation."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    state = copy.deepcopy(conv.state_json or {})
    stack = copy.deepcopy(state.get("tech_stack") or {})
    recs = list(stack.get("recommendations") or [])

    target = next((r for r in recs if r.get("id") == rec_id), None)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Technology recommendation '{rec_id}' not found.",
        )

    if payload.technology_name is not None:
        target["technology_name"] = payload.technology_name.strip()
        if payload.status is None:
            target["status"] = "MODIFIED"
    if payload.user_note is not None:
        target["user_note"] = payload.user_note.strip() or None
    if payload.status is not None:
        target["status"] = payload.status

    stack["recommendations"] = recs
    state["tech_stack"] = stack
    conv.state_json = state
    flag_modified(conv, "state_json")
    rebuild_and_save_brief(db, project, conv)
    db.commit()
    db.refresh(conv)
    return copy.deepcopy((conv.state_json or {}).get("tech_stack") or stack)
