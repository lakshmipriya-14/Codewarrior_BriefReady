"""Right-side assistant bot service: answers doubts and applies real prompt/scope/tech-stack updates."""

from __future__ import annotations

import copy
import logging
import re
import uuid
from typing import Any, Optional

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.models.db_models import Conversation, Project, Requirement, RequirementStatus
from app.prompts.system_prompts import ASSISTANT_COMPANION_PROMPT
from app.services.llm_service import LLMUnavailableError, llm_service
from app.services.persistence import (
    compute_discovery_metrics,
    compute_requirements_summary,
    rebuild_and_save_brief,
    serialize_requirement,
)
from app.services.tech_stack_engine import generate_tech_stack

logger = logging.getLogger(__name__)

# Known tech swap keywords for deterministic fallback when Gemini is unavailable
SWAP_TARGETS = [
    ("mysql", "Database", "MySQL"),
    ("postgresql", "Database", "PostgreSQL"),
    ("postgres", "Database", "PostgreSQL"),
    ("mongodb", "Database", "MongoDB"),
    ("mongo", "Database", "MongoDB"),
    ("sqlite", "Database", "SQLite"),
    ("firebase", "Database", "Firebase Firestore"),
    ("supabase", "Database", "Supabase (PostgreSQL)"),
    ("vue", "Frontend", "Vue 3"),
    ("angular", "Frontend", "Angular"),
    ("svelte", "Frontend", "SvelteKit"),
    ("next.js", "Frontend", "Next.js (React)"),
    ("nextjs", "Frontend", "Next.js (React)"),
    ("react native", "Frontend", "React Native (Expo)"),
    ("flutter", "Frontend", "Flutter"),
    ("react", "Frontend", "React + Vite"),
    ("fastapi", "Backend", "FastAPI (Python)"),
    ("django", "Backend", "Django (Python)"),
    ("express", "Backend", "Node.js (Express)"),
    ("node.js", "Backend", "Node.js (Express)"),
    ("nodejs", "Backend", "Node.js (Express)"),
    ("stripe", "APIs and Integrations", "Stripe"),
    ("razorpay", "APIs and Integrations", "Razorpay"),
    ("paypal", "APIs and Integrations", "PayPal"),
    ("netlify", "Hosting and Deployment", "Netlify"),
    ("vercel", "Hosting and Deployment", "Vercel"),
    ("render", "Hosting and Deployment", "Render"),
    ("railway", "Hosting and Deployment", "Railway"),
    ("aws", "Hosting and Deployment", "AWS"),
]


def _ensure_tech_stack(db: Session, project: Project, conv: Conversation) -> dict[str, Any]:
    state = dict(conv.state_json or {})
    stack = state.get("tech_stack")
    if not stack or not stack.get("recommendations"):
        rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
        stack = generate_tech_stack(
            {
                "title": project.title,
                "initial_idea": project.initial_idea,
                "category": project.category,
                "domain": project.domain,
                "main_objective": project.main_objective,
                "potential_users": list(project.potential_users or []),
            },
            [serialize_requirement(r) for r in rows],
            skipped_area_keys=list(state.get("skipped_area_keys") or []),
        )
        state["tech_stack"] = stack
        conv.state_json = state
        db.flush()
    return stack


def _apply_tech_updates(
    stack: dict[str, Any],
    updates: list[dict[str, Any]],
) -> list[str]:
    recs = list(stack.get("recommendations") or [])
    changed: list[str] = []

    for upd in updates:
        target_id = upd.get("id")
        target_cat = (upd.get("category") or "").lower()
        new_name = (upd.get("technology_name") or "").strip()
        new_status = (upd.get("status") or "").upper()
        user_note = upd.get("user_note")

        match = None
        if target_id:
            match = next((r for r in recs if r.get("id") == target_id), None)
        if not match and target_cat:
            match = next((r for r in recs if (r.get("category") or "").lower() == target_cat), None)

        if match:
            if new_name:
                match["technology_name"] = new_name
            if new_status in ("CONFIRMED", "MODIFIED", "REJECTED", "PENDING_CONFIRMATION"):
                match["status"] = new_status
            if user_note:
                match["user_note"] = str(user_note).strip()
            changed.append(f"{match['category']}: {match['technology_name']} ({match['status'].replace('_', ' ').title()})")
        elif new_name and upd.get("category"):
            recs.append(
                {
                    "id": f"rec_custom_{uuid.uuid4().hex[:8]}",
                    "category": upd["category"],
                    "technology_name": new_name,
                    "purpose": "Added at your request",
                    "reason": "Explicitly requested during assistant chat.",
                    "advantages": [],
                    "limitations": [],
                    "alternatives": [],
                    "status": new_status if new_status in ("CONFIRMED", "MODIFIED") else "MODIFIED",
                    "user_note": user_note,
                    "origin": "user_manual",
                }
            )
            changed.append(f"{upd['category']}: {new_name} (Added)")

    stack["recommendations"] = recs
    return changed


def _deterministic_assistant(
    message: str,
    project: Project,
    conv: Conversation,
    stack: dict[str, Any],
) -> dict[str, Any]:
    lower = message.lower().strip()

    # 1. Accept all recommended tech stack items
    if any(p in lower for p in ["accept all", "approve all", "confirm all tech", "accept tech", "looks good", "use this stack", "approve stack"]):
        updates = [
            {"id": r["id"], "category": r["category"], "status": "CONFIRMED"}
            for r in (stack.get("recommendations") or [])
            if r.get("status") != "REJECTED"
        ]
        return {
            "action_type": "update_tech_stack",
            "reply": "Done! I marked the recommended project technologies as Confirmed in your brief. You can still modify or reject any item anytime from the Project Brief page.",
            "tech_updates": updates,
            "suggested_follow_ups": ["Switch database to MySQL", "Open Project Brief"],
        }

    # 2. Explicit prompt / idea update
    idea_triggers = [
        "change my idea",
        "change the idea",
        "change my prompt",
        "change the prompt",
        "change my project prompt",
        "change project prompt",
        "update my idea",
        "update the idea",
        "update my prompt",
        "update the prompt",
        "update my project prompt",
        "edit my prompt",
        "edit my idea",
        "actually i want",
        "change project to",
    ]
    if any(t in lower for t in idea_triggers):
        cleaned = re.sub(
            r"^(please\s+)?(change|update|edit)\s+(my|the)\s+(project\s+)?(idea|prompt|project)\s+(to|into)\s+",
            "",
            message.strip(),
            flags=re.IGNORECASE,
        ).strip()
        new_idea = cleaned if len(cleaned) >= 6 else message.strip()
        return {
            "action_type": "update_idea",
            "reply": f'Updated your project prompt to: "{new_idea}". Your brief overview and discovery context now reflect this direction.',
            "updated_initial_idea": new_idea,
            "updated_objective": new_idea,
            "suggested_follow_ups": ["Refresh tech stack for this idea", "What should we clarify next?"],
        }

    # 3. Tech stack swap/remove
    if any(k in lower for k in ["use ", "switch ", "replace ", "change ", "prefer ", "instead of", "remove "]):
        for kw, cat, pretty in SWAP_TARGETS:
            if kw in lower:
                if "remove " in lower and kw in lower:
                    return {
                        "action_type": "update_tech_stack",
                        "reply": f"Removed {pretty} ({cat}) from your active recommendations and excluded it from the exported brief.",
                        "tech_updates": [{"category": cat, "status": "REJECTED"}],
                        "suggested_follow_ups": ["Why does this matter?", "Suggest an alternative"],
                    }
                return {
                    "action_type": "update_tech_stack",
                    "reply": f"Updated your **{cat}** recommendation to **{pretty}** and marked it as Modified in your brief.",
                    "tech_updates": [
                        {
                            "category": cat,
                            "technology_name": pretty,
                            "status": "MODIFIED",
                            "user_note": "Requested via assistant chat",
                        }
                    ],
                    "suggested_follow_ups": [f"Why is {pretty} a good fit?", "Confirm the rest of the stack"],
                }

    # 4. Add a requirement explicitly
    if any(lower.startswith(p) for p in ["add ", "include ", "we also need ", "i also need ", "also add "]):
        cleaned = re.sub(
            r"^(please\s+)?(also\s+)?(add|include|we also need|i also need)\s+",
            "",
            message.strip(),
            flags=re.IGNORECASE,
        ).strip().rstrip(".")
        title = cleaned[:72].capitalize() if cleaned else "Additional Requirement"
        return {
            "action_type": "add_requirement",
            "reply": f'Added **"{title}"** to your Confirmed Requirements with your message saved as source evidence.',
            "requirement_to_add": {
                "area": "Additional Scope",
                "title": title,
                "description": f"Requested directly via assistant: {message.strip()}",
                "source_evidence": message.strip(),
            },
            "suggested_follow_ups": ["Update the tech stack", "Change my project prompt"],
        }

    # 5. Clarifying doubts about tech stack or current question
    q = conv.current_question or {}
    if any(k in lower for k in ["tech", "stack", "database", "mysql", "postgres", "react", "next.js", "backend", "frontend", "hosting", "socket"]):
        recs = [r for r in (stack.get("recommendations") or []) if r.get("status") != "REJECTED"]
        summary_lines = [
            f"• {r['category']}: {r['technology_name']} — {r['purpose']}"
            for r in recs[:5]
        ]
        joined = "\n".join(summary_lines) if summary_lines else "No tech recommendations yet."
        return {
            "action_type": "clarify",
            "reply": (
                f"Here is the right-sized stack currently suggested for your project ({stack.get('project_complexity', 'Moderate')} complexity):\n"
                f"{joined}\n\n"
                "You can ask me to swap any choice (for example, \"Use MySQL instead\") or approve the whole list."
            ),
            "suggested_follow_ups": ["Switch database to MySQL", "Accept all recommended tech"],
        }

    if q.get("question_text"):
        return {
            "action_type": "clarify",
            "reply": (
                f"For the current question (**{q.get('area', 'Discovery')}**): "
                f"{q.get('why_it_matters', 'This decision shapes your final scope and build effort.')} "
                "You can pick any option directly in the chat, or tell me to change your project prompt anytime."
            ),
            "suggested_follow_ups": ["Explain the tech stack", "Change my project prompt to ..."],
        }

    return {
        "action_type": "clarify",
        "reply": (
            "I can help clarify any option or technology, add a missing feature, or update your project prompt. "
            "Try asking \"Why this tech stack?\", \"Use MySQL instead\", or \"Add dark mode\"."
        ),
        "suggested_follow_ups": ["Explain the tech stack", "Add coupon codes"],
    }


def handle_assistant_message(
    db: Session,
    project: Project,
    conv: Conversation,
    message: str,
    context_mode: str = "general",
) -> dict[str, Any]:
    """Process a message inside the right-side assistant bot and persist any real edits."""
    cleaned = message.strip()
    stack = _ensure_tech_stack(db, project, conv)
    rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    ai_mode = "fallback"
    result: Optional[dict[str, Any]] = None

    if llm_service.is_available:
        try:
            payload = {
                "context_mode": context_mode,
                "user_message": cleaned,
                "project": {
                    "title": project.title,
                    "initial_idea": project.initial_idea,
                    "category": project.category,
                    "domain": project.domain,
                    "main_objective": project.main_objective,
                },
                "current_question": conv.current_question,
                "requirements_brief": [
                    {"area": r.area, "title": r.title, "status": r.status.value}
                    for r in rows[:20]
                ],
                "tech_stack": [
                    {
                        "id": r.get("id"),
                        "category": r.get("category"),
                        "technology_name": r.get("technology_name"),
                        "status": r.get("status"),
                        "alternatives": [a.get("name") for a in (r.get("alternatives") or [])],
                    }
                    for r in (stack.get("recommendations") or [])
                ],
            }
            data = llm_service.generate_json(
                system_prompt=ASSISTANT_COMPANION_PROMPT,
                user_payload=payload,
                required_keys=["action_type", "reply"],
                temperature=0.25,
                max_attempts=1,
            )
            result = data
            ai_mode = "gemini"
        except LLMUnavailableError as exc:
            logger.warning("Assistant falling back: %s", exc)

    if result is None:
        result = _deterministic_assistant(cleaned, project, conv, stack)

    action_type = result.get("action_type", "clarify")
    changes_summary: list[str] = []

    if action_type == "update_idea" and result.get("updated_initial_idea"):
        project.initial_idea = str(result["updated_initial_idea"]).strip()
        if result.get("updated_objective"):
            project.main_objective = str(result["updated_objective"]).strip()
        changes_summary.append("Project prompt updated")
        # Refresh tech recommendations gently in case scope shifted meaningfully
        state = copy.deepcopy(conv.state_json or {})
        updated_stack = generate_tech_stack(
            {
                "title": project.title,
                "initial_idea": project.initial_idea,
                "category": project.category,
                "domain": project.domain,
                "main_objective": project.main_objective,
                "potential_users": list(project.potential_users or []),
            },
            [serialize_requirement(r) for r in rows],
            skipped_area_keys=list(state.get("skipped_area_keys") or []),
            existing_stack=stack,
        )
        state["tech_stack"] = copy.deepcopy(updated_stack)
        conv.state_json = state
        flag_modified(conv, "state_json")
        stack = updated_stack

    elif action_type == "add_requirement" and isinstance(result.get("requirement_to_add"), dict):
        req_data = result["requirement_to_add"]
        title = str(req_data.get("title") or "Additional Requirement").strip()[:255]
        new_req = Requirement(
            project_id=project.id,
            req_key=f"assistant_{uuid.uuid4().hex[:10]}",
            area=str(req_data.get("area") or "Additional Scope").strip()[:120],
            title=title,
            description=str(req_data.get("description") or cleaned).strip(),
            status=RequirementStatus.CONFIRMED,
            origin="user_manual",
            source_evidence=cleaned,
            priority="medium",
            vague_terms=[],
        )
        db.add(new_req)
        changes_summary.append(f"Added requirement: {title}")

    elif action_type == "update_tech_stack" and result.get("tech_updates"):
        changed = _apply_tech_updates(stack, list(result["tech_updates"]))
        if changed:
            state = copy.deepcopy(conv.state_json or {})
            state["tech_stack"] = copy.deepcopy(stack)
            conv.state_json = state
            flag_modified(conv, "state_json")
            changes_summary.extend(changed)

    db.flush()
    brief = rebuild_and_save_brief(db, project, conv)
    db.commit()
    db.refresh(project)
    db.refresh(conv)
    db.refresh(brief)

    updated_rows = db.query(Requirement).filter(Requirement.project_id == project.id).all()

    return {
        "action_type": action_type,
        "reply": str(result.get("reply") or "").replace("**", ""),
        "changes": changes_summary,
        "suggested_follow_ups": list(result.get("suggested_follow_ups") or [])[:3],
        "project": {
            "id": project.id,
            "title": project.title,
            "initial_idea": project.initial_idea,
            "category": project.category,
            "domain": project.domain,
            "main_objective": project.main_objective,
            "potential_users": list(project.potential_users or []),
            "requirement_areas": list(project.requirement_areas or []),
            "status": project.status,
            "ai_mode": project.ai_mode,
        },
        "tech_stack": stack,
        "brief": brief.content_json,
        "discovery_metrics": compute_discovery_metrics(project, conv, updated_rows),
        "requirements_summary": compute_requirements_summary(updated_rows),
        "ai_mode": ai_mode,
    }
