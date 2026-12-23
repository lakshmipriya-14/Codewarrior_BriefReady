"""Pydantic schemas for the dynamic structured project brief."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class BriefUpdateRequest(BaseModel):
    content_json: dict[str, Any] = Field(...)
    edited_fields: list[str] = Field(default_factory=list)


class BriefRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    content_json: dict[str, Any]
    is_finalized: bool
    version: int
    user_edited_fields: list[str]
    created_at: datetime
    updated_at: datetime


class BriefFinalizeRequest(BaseModel):
    acknowledge_open_items: bool = True
    final_notes: Optional[str] = Field(default=None, max_length=2000)
