"""Project lifecycle API endpoints including fast SSE staged discovery startup."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import Project
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectRead,
    ProjectStartResponse,
    ProjectSummary,
)
from app.services.fast_start import start_project_fast, stream_project_start
from app.services.persistence import get_project_or_404

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=list[ProjectSummary])
def list_projects(db: Session = Depends(get_db)):
    """List saved discovery projects ordered by most recently updated."""
    return db.query(Project).order_by(Project.updated_at.desc()).limit(50).all()


@router.post("", response_model=ProjectStartResponse, status_code=status.HTTP_201_CREATED)
def start_project(payload: ProjectCreateRequest, db: Session = Depends(get_db)):
    """Create a project using the optimized single-pass initialization."""
    idea = payload.initial_idea.strip()
    if len(idea) < 5:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter at least a short sentence describing your project idea.",
        )
    data = start_project_fast(db, idea)
    return ProjectStartResponse(**data)


@router.post("/stream")
def start_project_stream(payload: ProjectCreateRequest, db: Session = Depends(get_db)):
    """Stream real-time Server-Sent Events (SSE) for each genuine startup stage."""
    idea = payload.initial_idea.strip()
    if len(idea) < 5:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter at least a short sentence describing your project idea.",
        )

    def _event_generator():
        try:
            for evt in stream_project_start(db, idea):
                event_name = evt.get("event", "message")
                yield f"event: {event_name}\ndata: {json.dumps(evt, ensure_ascii=False)}\n\n"
        except Exception as exc:
            err_payload = {
                "event": "error",
                "message": "We could not finish setting up your project right now. Please try again.",
                "detail": str(exc)[:200],
            }
            yield f"event: error\ndata: {json.dumps(err_payload)}\n\n"

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: str, db: Session = Depends(get_db)):
    """Retrieve a single project's metadata and discovered areas."""
    return get_project_or_404(db, project_id)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str, db: Session = Depends(get_db)):
    """Delete a project and all related discovery data."""
    project = get_project_or_404(db, project_id)
    db.delete(project)
    db.commit()
