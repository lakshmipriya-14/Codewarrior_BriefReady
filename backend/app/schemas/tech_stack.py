"""Pydantic schemas for dynamic technology stack recommendations."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

TechCategory = Literal[
    "Frontend",
    "Backend",
    "Database",
    "AI/ML",
    "APIs and Integrations",
    "Authentication and Security",
    "Hosting and Deployment",
    "Additional Tools",
]

TechStatus = Literal["PENDING_CONFIRMATION", "CONFIRMED", "REJECTED", "MODIFIED"]


class TechAlternative(BaseModel):
    name: str
    note: str


class TechRecommendationItem(BaseModel):
    id: str
    category: str
    technology_name: str
    purpose: str
    reason: str
    advantages: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    alternatives: list[TechAlternative] = Field(default_factory=list)
    status: TechStatus = "PENDING_CONFIRMATION"
    user_note: Optional[str] = None
    origin: str = "ai_suggestion"


class TechStackPayload(BaseModel):
    project_complexity: str = "Simple"
    expected_scale: str = "To be confirmed"
    key_constraints: list[str] = Field(default_factory=list)
    summary: str = ""
    recommendations: list[TechRecommendationItem] = Field(default_factory=list)
    note_about_scope: str = (
        "These recommendations are tailored solely for building your project and are "
        "marked Pending Confirmation until you approve, modify, or reject them."
    )
    ai_mode: str = "fallback"


class TechRecommendationUpdateRequest(BaseModel):
    status: Optional[TechStatus] = None
    technology_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    user_note: Optional[str] = Field(default=None, max_length=1000)
