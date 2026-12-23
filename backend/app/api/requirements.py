"""Requirements retrieval and review endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import Requirement, RequirementStatus
from app.schemas.requirements import (
    RequirementCreateRequest,
    RequirementRead,
    RequirementsGroupedResponse,
    RequirementUpdateRequest,
)
from app.services.persistence import (
    get_conversation_or_404,
    get_project_or_404,
    rebuild_and_save_brief,
)

router = APIRouter(tags=["Requirements"])


@router.get("/projects/{project_id}/requirements", response_model=RequirementsGroupedResponse)
def get_project_requirements(project_id: str, db: Session = Depends(get_db)):
    """Return all requirements grouped into Confirmed, Unclear, Missing, Pending Confirmation, and Rejected."""
    project = get_project_or_404(db, project_id)
    rows = (
        db.query(Requirement)
        .filter(Requirement.project_id == project.id)
        .order_by(Requirement.created_at.asc())
        .all()
    )
    grouped = {
        "confirmed": [],
        "unclear": [],
        "missing": [],
        "pending_confirmation": [],
        "rejected": [],
    }
    for row in rows:
        item = RequirementRead.model_validate(row)
        if row.status == RequirementStatus.CONFIRMED:
            grouped["confirmed"].append(item)
        elif row.status == RequirementStatus.UNCLEAR:
            grouped["unclear"].append(item)
        elif row.status == RequirementStatus.MISSING:
            grouped["missing"].append(item)
        elif row.status == RequirementStatus.PENDING_CONFIRMATION:
            grouped["pending_confirmation"].append(item)
        else:
            grouped["rejected"].append(item)

    return RequirementsGroupedResponse(
        project_id=project.id,
        **grouped,
        counts={k: len(v) for k, v in grouped.items()},
    )


@router.post(
    "/projects/{project_id}/requirements",
    response_model=RequirementRead,
    status_code=status.HTTP_201_CREATED,
)
def add_manual_requirement(
    project_id: str,
    payload: RequirementCreateRequest,
    db: Session = Depends(get_db),
):
    """Add a requirement manually from the review or brief workspace."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)

    req = Requirement(
        project_id=project.id,
        req_key=f"manual_{uuid.uuid4().hex[:10]}",
        area=payload.area.strip(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        status=payload.status,
        origin="user_manual",
        source_evidence=payload.source_evidence.strip() if payload.source_evidence else "Added manually by user",
        priority=payload.priority,
        vague_terms=[],
    )
    db.add(req)
    db.flush()
    rebuild_and_save_brief(db, project, conv)
    db.commit()
    db.refresh(req)
    return RequirementRead.model_validate(req)


@router.patch("/requirements/{req_id}", response_model=RequirementRead)
def update_requirement(
    req_id: str,
    payload: RequirementUpdateRequest,
    db: Session = Depends(get_db),
):
    """Confirm, edit, clarify, or reject a requirement or pending AI suggestion."""
    req = db.query(Requirement).filter(Requirement.id == req_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requirement '{req_id}' not found.",
        )

    if payload.title is not None:
        req.title = payload.title.strip()
    if payload.description is not None:
        req.description = payload.description.strip()
    if payload.area is not None:
        req.area = payload.area.strip()
    if payload.status is not None:
        req.status = payload.status
        if payload.status == RequirementStatus.CONFIRMED:
            req.origin = "user_manual" if req.origin == "ai_suggestion" else req.origin
            if not req.source_evidence:
                req.source_evidence = "Explicitly confirmed by user during review"
            req.clarification_needed = None
            req.contradiction_note = None
            req.vague_terms = []
    if payload.clarification_needed is not None:
        req.clarification_needed = payload.clarification_needed.strip() or None
    if payload.source_evidence is not None:
        req.source_evidence = payload.source_evidence.strip() or None
    if payload.contradiction_note is not None:
        req.contradiction_note = payload.contradiction_note.strip() or None
    if payload.priority is not None:
        req.priority = payload.priority

    db.flush()
    project = get_project_or_404(db, req.project_id)
    conv = get_conversation_or_404(db, req.project_id)
    rebuild_and_save_brief(db, project, conv)
    db.commit()
    db.refresh(req)
    return RequirementRead.model_validate(req)


@router.delete("/requirements/{req_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_requirement(req_id: str, db: Session = Depends(get_db)):
    """Remove a requirement entry from the project."""
    req = db.query(Requirement).filter(Requirement.id == req_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requirement '{req_id}' not found.",
        )
    project_id = req.project_id
    db.delete(req)
    db.flush()
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    rebuild_and_save_brief(db, project, conv)
    db.commit()
