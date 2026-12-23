"""Pydantic schemas for project endpoints."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreateRequest(BaseModel):
    initial_idea: str = Field(
        ...,
        min_length=5,
        max_length=4000,
        description="A simple sentence or description of the project idea.",
    )


class ProjectSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    initial_idea: str
    category: str
    domain: str
    status: str
    ai_mode: str
    created_at: datetime
    updated_at: datetime


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    initial_idea: str
    category: str
    domain: str
    main_objective: str
    potential_users: list[str]
    requirement_areas: list[dict[str, Any]]
    status: str
    ai_mode: str
    created_at: datetime
    updated_at: datetime


class ProjectStartResponse(BaseModel):
    project: ProjectRead
    conversation_id: str
    messages: list[dict[str, Any]]
    current_question: Optional[dict[str, Any]] = None
    discovery_metrics: dict[str, Any]
    requirements_summary: dict[str, Any]
    brief: dict[str, Any]
    ai_mode: str
    ai_notice: Optional[str] = None
