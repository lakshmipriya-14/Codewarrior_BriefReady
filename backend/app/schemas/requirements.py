"""Pydantic schemas for requirement items and classifications."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.db_models import RequirementStatus


class RequirementCreateRequest(BaseModel):
    area: str = Field(default="General", min_length=1, max_length=120)
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(default="", max_length=2000)
    status: RequirementStatus = RequirementStatus.CONFIRMED
    source_evidence: Optional[str] = Field(default=None, max_length=2000)
    priority: str = Field(default="medium", pattern="^(high|medium|low)$")


class RequirementUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    area: Optional[str] = Field(default=None, min_length=1, max_length=120)
    status: Optional[RequirementStatus] = None
    clarification_needed: Optional[str] = Field(default=None, max_length=1000)
    source_evidence: Optional[str] = Field(default=None, max_length=2000)
    contradiction_note: Optional[str] = Field(default=None, max_length=1000)
    priority: Optional[str] = Field(default=None, pattern="^(high|medium|low)$")


class RequirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    req_key: str
    area: str
    title: str
    description: str
    status: RequirementStatus
    origin: str
    source_evidence: Optional[str] = None
    source_message_id: Optional[str] = None
    clarification_needed: Optional[str] = None
    vague_terms: list[str]
    contradiction_note: Optional[str] = None
    priority: str
    created_at: datetime
    updated_at: datetime


class RequirementsGroupedResponse(BaseModel):
    project_id: str
    confirmed: list[RequirementRead]
    unclear: list[RequirementRead]
    missing: list[RequirementRead]
    pending_confirmation: list[RequirementRead]
    rejected: list[RequirementRead]
    counts: dict[str, int]
