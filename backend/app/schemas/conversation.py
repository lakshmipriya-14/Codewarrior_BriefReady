"""Pydantic schemas for conversation, questions, answers, and explanations."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class QuestionOption(BaseModel):
    id: str
    label: str
    short_description: Optional[str] = None
    is_help_option: bool = False


class AdaptiveQuestion(BaseModel):
    question_id: str
    topic_key: str
    area: str
    question_text: str
    why_it_matters: str
    input_type: str = "single_choice_or_text"  # single_choice_or_text | multi_choice_or_text | text
    options: list[QuestionOption] = Field(default_factory=list)
    follow_up_for_req_key: Optional[str] = None
    suggested_by_ai: bool = False
    allow_free_text: bool = True
    is_clarification: bool = False
    related_evidence: Optional[str] = None


class AnswerRequest(BaseModel):
    answer_text: str = Field(..., min_length=1, max_length=4000)
    selected_option_id: Optional[str] = None
    selected_option_label: Optional[str] = None
    request_explanation: bool = False
    question_id: Optional[str] = None


class ExplainRequest(BaseModel):
    question_id: Optional[str] = None
    depth: str = Field(
        default="standard",
        pattern="^(brief|standard|detailed)$",
    )
    focus: str = Field(
        default="options",
        pattern="^(options|why_it_matters|both)$",
    )
    specific_term: Optional[str] = Field(default=None, max_length=200)


class ReviseAnswerRequest(BaseModel):
    new_answer_text: str = Field(..., min_length=1, max_length=4000)
    selected_option_id: Optional[str] = None
    selected_option_label: Optional[str] = None


class ExplanationPayload(BaseModel):
    question_id: str
    topic_key: str
    summary: str
    option_explanations: list[dict[str, str]] = Field(default_factory=list)
    why_it_matters: str
    real_world_examples: list[str] = Field(default_factory=list)
    depth: str = "standard"
    returns_to_question: Optional[dict[str, Any]] = None


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    role: str
    message_type: str
    content: str
    metadata_json: dict[str, Any]
    sequence_number: int
    created_at: datetime


class ConversationResponse(BaseModel):
    conversation_id: str
    project_id: str
    messages: list[MessageRead]
    current_question: Optional[dict[str, Any]] = None
    questions_asked_count: int
    is_complete: bool
    discovery_metrics: dict[str, Any]
    ai_mode: str
    ai_notice: Optional[str] = None


class TurnResponse(BaseModel):
    project: dict[str, Any]
    conversation_id: str
    messages: list[MessageRead]
    new_messages: list[MessageRead]
    current_question: Optional[dict[str, Any]] = None
    explanation: Optional[dict[str, Any]] = None
    is_complete: bool
    discovery_metrics: dict[str, Any]
    requirements_summary: dict[str, Any]
    alerts: list[dict[str, Any]] = Field(default_factory=list)
    brief: dict[str, Any]
    ai_mode: str
    ai_notice: Optional[str] = None
