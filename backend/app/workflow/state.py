"""Structured LangGraph conversation state schema for BriefReady."""

from __future__ import annotations

from typing import Any, Optional, TypedDict


class DiscoveryState(TypedDict, total=False):
    # Action trigger
    action: str  # "start" | "answer" | "explain" | "next_question" | "generate_brief"

    # Core project context
    project_id: str
    initial_idea: str
    project_type: str
    title: str
    category: str
    domain: str
    main_objective: str
    potential_users: list[str]
    understanding_summary: str

    # Candidate requirement areas (NOT confirmed requirements)
    requirement_areas: list[dict[str, Any]]
    skipped_area_keys: list[str]

    # Conversation tracking
    history: list[dict[str, Any]]
    user_messages: list[dict[str, Any]]
    answer_map: dict[str, str]
    asked_question_ids: list[str]
    asked_topic_keys: list[str]
    current_question: Optional[dict[str, Any]]
    latest_answer: Optional[str]
    selected_option_id: Optional[str]
    explanation_depth: str
    explanation_focus: str
    specific_term: Optional[str]

    # Intermediate interpretation & outputs
    interpretation: Optional[dict[str, Any]]
    explanation: Optional[dict[str, Any]]
    alerts: list[dict[str, Any]]

    # Structured evidence-linked requirements
    requirements: list[dict[str, Any]]

    # Dynamic brief
    existing_brief: Optional[dict[str, Any]]
    user_edited_fields: list[str]
    brief_version: int
    brief: Optional[dict[str, Any]]

    # Discovery status
    is_complete: bool
    completion_reason: Optional[str]
    ai_mode: str
    help_requests_count: int
