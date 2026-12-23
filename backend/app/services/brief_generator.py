"""Dynamic structured project brief generator (never invents confirmed requirements)."""

from __future__ import annotations

from typing import Any

TBC = "To be confirmed"


def _infer_pages_and_screens(
    category: str,
    confirmed: list[dict[str, Any]],
    skipped_keys: set[str],
) -> list[str]:
    blob = " ".join(
        f"{r.get('title', '')} {r.get('description', '')} {r.get('area', '')} {r.get('source_evidence') or ''}".lower()
        for r in confirmed
    )
    pages: list[str] = ["Home / Landing Page"]
    cat = (category or "").lower()

    if "e-commerce" in cat or "commerce" in cat:
        pages.extend(["Product Catalogue / Listing Page", "Product Detail Page"])
        if "shopping_cart" not in skipped_keys and any(k in blob for k in ["direct", "cart", "checkout", "online payment", "cash on delivery"]):
            pages.extend(["Shopping Cart Page", "Checkout Page", "Order Confirmation Page"])
        if any(k in blob for k in ["contact", "seller", "enquiry", "inquiry", "whatsapp"]):
            pages.append("Product Enquiry / Contact Page")
        if any(k in blob for k in ["account", "sign up", "register", "order history"]):
            pages.extend(["Customer Sign-In / Account Page", "Order History Page"])
        if any(k in blob for k in ["tracking", "track"]):
            pages.append("Order Tracking Page")
        if any(k in blob for k in ["admin", "dashboard"]):
            pages.append("Admin Dashboard (Products & Orders)")
    elif "real-time" in cat or "collaboration" in cat:
        pages.extend(["Workspace Directory", "Live Collaboration Room / Board", "Sign-In & Invite Screen"])
        if any(k in blob for k in ["history", "search"]):
            pages.append("Activity History & Search View")
        if any(k in blob for k in ["role", "admin", "owner"]):
            pages.append("Workspace Settings & Member Permissions")
    elif "booking" in cat:
        pages.extend(["Services Overview Page", "Availability & Booking Form", "Booking Confirmation Screen"])
        if any(k in blob for k in ["account", "reschedul", "login"]):
            pages.append("Client Bookings Portal")
        if any(k in blob for k in ["admin", "staff", "calendar"]):
            pages.append("Admin & Staff Schedule Dashboard")
    elif "portfolio" in cat or "showcase" in cat:
        pages.extend(["Work / Projects Showcase", "Project Detail / Case Study", "About & Contact Page"])
    else:
        if any(k in blob for k in ["login", "account", "role"]):
            pages.extend(["Sign-In / Registration Screen", "User Dashboard"])
        if any(k in blob for k in ["admin", "manage"]):
            pages.append("Admin Management Panel")
        if any(k in blob for k in ["enquir", "contact", "request"]):
            pages.append("Enquiry / Request Submission Page")

    return list(dict.fromkeys(pages))


def _infer_non_functional_requirements(
    project: dict[str, Any],
    confirmed: list[dict[str, Any]],
) -> list[str]:
    """Derive concrete non-functional requirements strictly from stated/confirmed inputs."""
    blob = " ".join(
        [str(project.get("category") or "")]
        + [f"{r.get('title', '')} {r.get('description', '')} {r.get('source_evidence') or ''}" for r in confirmed]
    ).lower()
    nfr: list[str] = []
    if any(k in blob for k in ["responsive", "mobile", "desktop", "browser", "phone"]):
        nfr.append("Responsive layout supporting desktop, tablet, and mobile browsers.")
    if any(k in blob for k in ["concurrent", "500+", "50 to 500", "scale", "real-time", "instant"]):
        nfr.append("Low-latency real-time synchronization supporting concurrent active users.")
    if any(k in blob for k in ["24 hours", "48 hours", "same-day", "business days", "next-day"]):
        nfr.append("Operational workflows and order notifications must support the confirmed fulfillment timeline.")
    if any(k in blob for k in ["account", "login", "admin dashboard", "role", "permission", "online payment"]):
        nfr.append("Secure authentication, HTTPS encryption, and role-based access enforcement on protected routes.")
    if any(k in blob for k in ["history", "save full", "order history", "records"]):
        nfr.append("Durable data persistence with regular automated backups.")
    if "portfolio" in (project.get("category") or "").lower():
        nfr.append("Fast static page loading and mobile-friendly media optimization.")
    return nfr


def _infer_technical_requirements(confirmed: list[dict[str, Any]]) -> list[str]:
    blob = " ".join(
        f"{r.get('description', '')} {r.get('source_evidence') or ''}".lower()
        for r in confirmed
    )
    tech: list[str] = []
    if any(k in blob for k in ["online payment", "both online", "subscription", "one-time payment", "stripe", "razorpay", "upi", "card"]):
        tech.append("Payment gateway integration (specific provider to be confirmed)")
    if any(k in blob for k in ["sms", "whatsapp"]):
        tech.append("SMS / WhatsApp messaging integration (provider to be confirmed)")
    if any(k in blob for k in ["email confirmation", "email notification", "email reminder"]):
        tech.append("Transactional email service integration")
    if any(k in blob for k in ["responsive website", "desktop & mobile browsers"]):
        tech.append("Responsive web application supporting desktop and mobile browsers")
    if any(k in blob for k in ["dedicated mobile app", "ios", "android"]):
        tech.append("Mobile application target (iOS / Android framework to be confirmed)")
    if any(k in blob for k in ["account", "login", "multiple roles", "admin dashboard"]):
        tech.append("Authentication and role-based access control")
    return tech


def build_project_brief(
    project: dict[str, Any],
    requirements: list[dict[str, Any]],
    skipped_area_keys: list[str] | None = None,
    existing_brief: dict[str, Any] | None = None,
    user_edited_fields: list[str] | None = None,
    version: int = 1,
    tech_stack: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble the structured brief from verified state (no invented confirmed requirements)."""
    skipped = set(skipped_area_keys or [])
    edited = set(user_edited_fields or [])
    prev = existing_brief or {}

    confirmed = [r for r in requirements if r.get("status") == "CONFIRMED"]
    unclear = [r for r in requirements if r.get("status") == "UNCLEAR"]
    missing = [r for r in requirements if r.get("status") == "MISSING"]
    pending = [r for r in requirements if r.get("status") == "PENDING_CONFIRMATION"]

    confirmed_items = [
        {
            "id": r.get("id"),
            "req_key": r.get("req_key"),
            "area": r.get("area", "General"),
            "title": r.get("title"),
            "description": r.get("description"),
            "source_evidence": r.get("source_evidence"),
            "origin": r.get("origin", "user"),
        }
        for r in confirmed
    ]

    features_and_modules = [
        f"{r['area']}: {r['title']}" for r in confirmed_items
    ]

    unresolved_decisions = []
    for r in unclear:
        note = r.get("contradiction_note") or r.get("clarification_needed") or "Needs clearer specification."
        unresolved_decisions.append(
            {
                "req_key": r.get("req_key"),
                "area": r.get("area"),
                "title": r.get("title"),
                "detail": note,
                "source_evidence": r.get("source_evidence"),
                "vague_terms": r.get("vague_terms") or [],
            }
        )

    missing_items = [
        {
            "req_key": r.get("req_key"),
            "area": r.get("area"),
            "title": r.get("title"),
            "detail": r.get("clarification_needed") or r.get("description") or TBC,
        }
        for r in missing
    ]

    pending_items = [
        {
            "req_key": r.get("req_key"),
            "area": r.get("area"),
            "title": r.get("title"),
            "description": r.get("description"),
            "origin": "ai_suggestion",
        }
        for r in pending
    ]

    target_users = list(project.get("potential_users") or [])
    user_roles = list(target_users) if target_users else []

    category = project.get("category") or TBC
    objective = project.get("main_objective") or TBC
    overview = objective if objective != TBC else TBC

    pages = _infer_pages_and_screens(category, confirmed, skipped) if confirmed else []
    nfr = _infer_non_functional_requirements(project, confirmed)
    tech_reqs = _infer_technical_requirements(confirmed)

    acceptance_criteria = []
    for r in confirmed_items:
        ev = r.get("source_evidence")
        if ev:
            acceptance_criteria.append(
                f"{r['title']} is verified to satisfy: \"{ev}\"."
            )
        else:
            acceptance_criteria.append(f"{r['title']} is implemented and approved by the client.")

    deliverables = [
        "Confirmed project scope & requirement specification",
        "Responsive interface layouts for approved screens",
    ]
    if confirmed_items:
        deliverables.append("Implemented application covering all confirmed functional requirements")
        deliverables.append("Verification against agreed acceptance criteria")
    deliverables.append("Deployment setup and handoff documentation")

    client_responsibilities = [
        "Review and resolve open items before development kick-off",
        "Provide final brand assets, copywriting, and business content",
        "Provide timely feedback during milestone reviews and acceptance testing",
    ]
    if any("payment" in t.lower() for t in tech_reqs):
        client_responsibilities.append("Set up and verify merchant payment gateway credentials")

    developer_responsibilities = [
        "Deliver confirmed features listed in this brief with clean, maintainable code",
        "Keep unconfirmed suggestions out of scope until explicitly approved",
        "Document setup steps, integrations, and configuration variables",
        "Validate core flows and responsive layout prior to handoff",
    ]

    effective_stack = tech_stack if tech_stack is not None else prev.get("recommended_tech_stack")

    generated: dict[str, Any] = {
        "project_title": project.get("title") or "Untitled Project",
        "category": category,
        "domain": project.get("domain") or TBC,
        "version": version,
        "project_overview": overview,
        "project_objectives": [objective] if objective != TBC else [],
        "target_users": target_users,
        "confirmed_requirements": confirmed_items,
        "non_functional_requirements": nfr,
        "features_and_modules": features_and_modules,
        "pages_and_screens": pages,
        "user_roles": user_roles,
        "technical_requirements": tech_reqs,
        "recommended_tech_stack": effective_stack,
        "deliverables_checklist": deliverables,
        "client_responsibilities": client_responsibilities,
        "developer_responsibilities": developer_responsibilities,
        "acceptance_criteria": acceptance_criteria,
        "unresolved_decisions": unresolved_decisions,
        "missing_information": missing_items,
        "pending_confirmation_suggestions": pending_items,
        "final_notes": prev.get("final_notes", ""),
    }

    always_live = {
        "confirmed_requirements",
        "unresolved_decisions",
        "missing_information",
        "pending_confirmation_suggestions",
        "recommended_tech_stack",
        "version",
    }
    for field in edited:
        if field not in always_live and field in prev:
            generated[field] = prev[field]

    return generated
