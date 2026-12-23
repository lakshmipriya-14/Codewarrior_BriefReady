"""Conversation, adaptive questioning, answer revision, and explanation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import Message, Requirement
from app.schemas.conversation import (
    AnswerRequest,
    ConversationResponse,
    ExplainRequest,
    MessageRead,
    ReviseAnswerRequest,
    TurnResponse,
)
from app.schemas.project import ProjectRead
from app.services.persistence import (
    build_state_from_db,
    compute_discovery_metrics,
    compute_requirements_summary,
    get_ai_notice,
    get_conversation_or_404,
    get_project_or_404,
    rebuild_and_save_brief,
    sync_requirements_to_db,
)
from app.workflow.graph import discovery_workflow

router = APIRouter(prefix="/projects/{project_id}", tags=["Conversation"])


def _next_sequence(db: Session, conversation_id: str) -> int:
    last = (
        db.query(Message.sequence_number)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.sequence_number.desc())
        .first()
    )
    return (last[0] + 1) if last else 1


@router.get("/conversation", response_model=ConversationResponse)
def get_conversation(project_id: str, db: Session = Depends(get_db)):
    """Retrieve full conversation history and active unanswered question."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)
    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.sequence_number.asc())
        .all()
    )
    rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    return ConversationResponse(
        conversation_id=conv.id,
        project_id=project.id,
        messages=[MessageRead.model_validate(m) for m in messages],
        current_question=conv.current_question,
        questions_asked_count=conv.questions_asked_count,
        is_complete=conv.is_complete,
        discovery_metrics=compute_discovery_metrics(project, conv, rows),
        ai_mode=project.ai_mode,
        ai_notice=get_ai_notice(project.ai_mode),
    )


@router.post("/answer", response_model=TurnResponse)
def send_answer(
    project_id: str,
    payload: AnswerRequest,
    db: Session = Depends(get_db),
):
    """Submit a user answer (option selection or free text) and advance the LangGraph workflow."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)

    answer_text = payload.answer_text.strip()
    if payload.selected_option_label and answer_text == payload.selected_option_id:
        answer_text = payload.selected_option_label

    seq = _next_sequence(db, conv.id)
    active_q = conv.current_question
    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        message_type="answer",
        content=answer_text,
        metadata_json={
            "question_id": payload.question_id or (active_q or {}).get("question_id"),
            "topic_key": (active_q or {}).get("topic_key"),
            "selected_option_id": payload.selected_option_id,
            "selected_option_label": payload.selected_option_label,
        },
        sequence_number=seq,
    )
    db.add(user_msg)
    db.flush()
    seq += 1

    action = "explain" if payload.request_explanation else "answer"
    state_input = build_state_from_db(
        db,
        project,
        conv,
        action=action,
        latest_answer=answer_text,
        selected_option_id=payload.selected_option_id,
    )

    result = discovery_workflow.invoke(state_input)
    ai_mode = result.get("ai_mode", project.ai_mode)
    project.ai_mode = ai_mode

    new_msgs: list[Message] = [user_msg]
    explanation = result.get("explanation")
    interp = result.get("interpretation") or {}

    # Persist updated LangGraph state (preserving any saved tech stack decisions)
    import copy
    from sqlalchemy.orm.attributes import flag_modified
    prev_state = copy.deepcopy(conv.state_json or {})
    conv.state_json = {
        "project_type": result.get("project_type", prev_state.get("project_type", "general")),
        "skipped_area_keys": list(result.get("skipped_area_keys") or []),
        "asked_question_ids": list(result.get("asked_question_ids") or []),
        "asked_topic_keys": list(result.get("asked_topic_keys") or []),
        "answer_map": dict(result.get("answer_map") or {}),
        "user_messages": list(result.get("user_messages") or []),
        "help_requests_count": int(result.get("help_requests_count") or 0),
        "tech_stack": prev_state.get("tech_stack"),
    }
    flag_modified(conv, "state_json")

    if explanation:
        exp_msg = Message(
            conversation_id=conv.id,
            role="ai",
            message_type="explanation",
            content=explanation.get("summary", "Here is a plain-language explanation of the options."),
            metadata_json={"explanation": explanation},
            sequence_number=seq,
        )
        db.add(exp_msg)
        db.flush()
        new_msgs.append(exp_msg)
        seq += 1
        # Keep the same unanswered question active!
        if active_q:
            return_q_msg = Message(
                conversation_id=conv.id,
                role="ai",
                message_type="question",
                content=f"Whenever you're ready, let's return to the question: {active_q.get('question_text', '')}",
                metadata_json={"question": active_q, "is_reasked_after_help": True},
                sequence_number=seq,
            )
            db.add(return_q_msg)
            db.flush()
            new_msgs.append(return_q_msg)
        conv.current_question = active_q
        rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
        brief = rebuild_and_save_brief(db, project, conv)
    else:
        rows = sync_requirements_to_db(
            db,
            project,
            result.get("requirements") or [],
            source_message_id=user_msg.id,
        )
        conv.questions_asked_count += 1
        conv.current_question = result.get("current_question")
        conv.is_complete = bool(result.get("is_complete"))
        if conv.is_complete:
            project.status = "ready_for_review"

        next_q = conv.current_question
        if next_q:
            q_msg = Message(
                conversation_id=conv.id,
                role="ai",
                message_type="question",
                content=next_q.get("question_text", ""),
                metadata_json={
                    "question": next_q,
                    "alerts": result.get("alerts") or [],
                },
                sequence_number=seq,
            )
            db.add(q_msg)
            db.flush()
            new_msgs.append(q_msg)
        elif conv.is_complete:
            summary_msg = Message(
                conversation_id=conv.id,
                role="ai",
                message_type="summary",
                content=result.get("completion_reason")
                or "Core discovery areas are complete! Open the Review Dashboard or Editable Brief to verify open items and finalize.",
                metadata_json={"is_complete": True},
                sequence_number=seq,
            )
            db.add(summary_msg)
            db.flush()
            new_msgs.append(summary_msg)

        brief = rebuild_and_save_brief(db, project, conv)

    db.commit()
    db.refresh(project)
    db.refresh(conv)
    db.refresh(brief)

    all_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.sequence_number.asc())
        .all()
    )

    return TurnResponse(
        project=ProjectRead.model_validate(project).model_dump(mode="json"),
        conversation_id=conv.id,
        messages=[MessageRead.model_validate(m) for m in all_messages],
        new_messages=[MessageRead.model_validate(m) for m in new_msgs],
        current_question=conv.current_question,
        explanation=explanation,
        is_complete=conv.is_complete,
        discovery_metrics=compute_discovery_metrics(project, conv, rows),
        requirements_summary=compute_requirements_summary(rows),
        alerts=result.get("alerts") or [],
        brief=brief.content_json,
        ai_mode=ai_mode,
        ai_notice=get_ai_notice(ai_mode),
    )


@router.post("/explain", response_model=TurnResponse)
def request_explanation(
    project_id: str,
    payload: ExplainRequest,
    db: Session = Depends(get_db),
):
    """Request a contextual explanation for the active question without losing position."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)

    active_q = conv.current_question
    if not active_q:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="There is no active question to explain right now.",
        )

    state_input = build_state_from_db(
        db,
        project,
        conv,
        action="explain",
        explanation_depth=payload.depth,
        explanation_focus=payload.focus,
        specific_term=payload.specific_term,
    )
    result = discovery_workflow.invoke(state_input)
    explanation = result.get("explanation")
    ai_mode = result.get("ai_mode", project.ai_mode)
    project.ai_mode = ai_mode

    conv.state_json = {
        **(conv.state_json or {}),
        "help_requests_count": int(result.get("help_requests_count") or 0),
    }

    seq = _next_sequence(db, conv.id)
    exp_msg = Message(
        conversation_id=conv.id,
        role="ai",
        message_type="explanation",
        content=(explanation or {}).get("summary", "Here is a plain-language explanation."),
        metadata_json={"explanation": explanation},
        sequence_number=seq,
    )
    db.add(exp_msg)
    db.commit()
    db.refresh(conv)

    rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    brief = rebuild_and_save_brief(db, project, conv)
    db.commit()

    all_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.sequence_number.asc())
        .all()
    )

    return TurnResponse(
        project=ProjectRead.model_validate(project).model_dump(mode="json"),
        conversation_id=conv.id,
        messages=[MessageRead.model_validate(m) for m in all_messages],
        new_messages=[MessageRead.model_validate(exp_msg)],
        current_question=active_q,
        explanation=explanation,
        is_complete=conv.is_complete,
        discovery_metrics=compute_discovery_metrics(project, conv, rows),
        requirements_summary=compute_requirements_summary(rows),
        alerts=[],
        brief=brief.content_json,
        ai_mode=ai_mode,
        ai_notice=get_ai_notice(ai_mode),
    )


@router.post("/next-question", response_model=TurnResponse)
def generate_next_question_endpoint(project_id: str, db: Session = Depends(get_db)):
    """Explicitly trigger generation of the next adaptive question."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)

    state_input = build_state_from_db(db, project, conv, action="next_question")
    result = discovery_workflow.invoke(state_input)
    ai_mode = result.get("ai_mode", project.ai_mode)
    project.ai_mode = ai_mode

    next_q = result.get("current_question")
    conv.current_question = next_q
    conv.is_complete = bool(result.get("is_complete"))
    new_msgs: list[Message] = []

    if next_q:
        seq = _next_sequence(db, conv.id)
        q_msg = Message(
            conversation_id=conv.id,
            role="ai",
            message_type="question",
            content=next_q.get("question_text", ""),
            metadata_json={"question": next_q},
            sequence_number=seq,
        )
        db.add(q_msg)
        db.flush()
        new_msgs.append(q_msg)

    rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    brief = rebuild_and_save_brief(db, project, conv)
    db.commit()

    all_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.sequence_number.asc())
        .all()
    )

    return TurnResponse(
        project=ProjectRead.model_validate(project).model_dump(mode="json"),
        conversation_id=conv.id,
        messages=[MessageRead.model_validate(m) for m in all_messages],
        new_messages=[MessageRead.model_validate(m) for m in new_msgs],
        current_question=conv.current_question,
        explanation=None,
        is_complete=conv.is_complete,
        discovery_metrics=compute_discovery_metrics(project, conv, rows),
        requirements_summary=compute_requirements_summary(rows),
        alerts=[],
        brief=brief.content_json,
        ai_mode=ai_mode,
        ai_notice=get_ai_notice(ai_mode),
    )


@router.post("/messages/{message_id}/revise", response_model=TurnResponse)
def revise_previous_answer(
    project_id: str,
    message_id: str,
    payload: ReviseAnswerRequest,
    db: Session = Depends(get_db),
):
    """Allow users to revisit and update a previous answer while preserving history integrity."""
    project = get_project_or_404(db, project_id)
    conv = get_conversation_or_404(db, project_id)

    target = (
        db.query(Message)
        .filter(Message.id == message_id, Message.conversation_id == conv.id, Message.role == "user")
        .first()
    )
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Previous user answer not found.",
        )

    old_text = target.content
    meta = dict(target.metadata_json or {})
    meta["revised_from"] = old_text
    target.content = payload.new_answer_text.strip()
    meta["selected_option_id"] = payload.selected_option_id
    meta["selected_option_label"] = payload.selected_option_label
    target.metadata_json = meta
    db.flush()

    topic = meta.get("topic_key")
    # Update linked requirement evidence and re-evaluate through LangGraph
    linked_q = {
        "question_id": meta.get("question_id") or f"rev_{topic}",
        "topic_key": topic or "general_input",
        "area": (topic or "General").replace("_", " ").title(),
        "question_text": f"Revising earlier answer for {topic or 'requirement'}",
    }
    state_input = build_state_from_db(
        db,
        project,
        conv,
        action="answer",
        current_question=linked_q,
        latest_answer=target.content,
        selected_option_id=payload.selected_option_id,
    )
    result = discovery_workflow.invoke(state_input)

    # Refresh state cleanly while preserving the existing active question if any
    saved = dict(conv.state_json or {})
    if topic:
        answer_map = dict(saved.get("answer_map") or {})
        answer_map[topic] = target.content
        saved["answer_map"] = answer_map
    saved["skipped_area_keys"] = list(result.get("skipped_area_keys") or [])
    conv.state_json = saved

    rows = sync_requirements_to_db(
        db,
        project,
        result.get("requirements") or [],
        source_message_id=target.id,
    )
    brief = rebuild_and_save_brief(db, project, conv)
    db.commit()

    all_messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.sequence_number.asc())
        .all()
    )

    return TurnResponse(
        project=ProjectRead.model_validate(project).model_dump(mode="json"),
        conversation_id=conv.id,
        messages=[MessageRead.model_validate(m) for m in all_messages],
        new_messages=[MessageRead.model_validate(target)],
        current_question=conv.current_question,
        explanation=None,
        is_complete=conv.is_complete,
        discovery_metrics=compute_discovery_metrics(project, conv, rows),
        requirements_summary=compute_requirements_summary(rows),
        alerts=result.get("alerts") or [],
        brief=brief.content_json,
        ai_mode=project.ai_mode,
        ai_notice=get_ai_notice(project.ai_mode),
    )
