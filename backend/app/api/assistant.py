"""API endpoint for the right-side BriefReady Assistant Bot."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.assistant_service import handle_assistant_message
from app.services.persistence import get_conversation_or_404, get_project_or_404

router = APIRouter(prefix="/projects/{project_id}", tags=["Assistant"])


class AssistantMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    context_mode: str = Field(default="general", pattern="^(general|tech_stack|prompt)$")


@router.post("/assistant")
def chat_with_assistant(
    project_id: str,
    payload: AssistantMessageRequest,
    db: Session = Depends(get_db),
):
    """Answer user doubts or apply real updates to the project prompt, requirements, or tech stack."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    return handle_assistant_message(
        db=db,
        project=project,
        conv=conv,
        message=payload.message,
        context_mode=payload.context_mode,
    )
