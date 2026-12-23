"""Deterministic requirement validation, vague-term detection, and contradiction checks."""

from __future__ import annotations

import re
from typing import Any, Optional

VAGUE_TERMS_MAP: dict[str, str] = {
    "fast": "What specific speed or duration do you expect (e.g., delivery within 24–48 hours, or page load under 2 seconds)?",
    "quick": "What exact timeframe should this meet (e.g., response within 2 hours or checkout in under 3 steps)?",
    "soon": "Do you have a concrete target date or timeframe in mind?",
    "cheap": "What target budget or price range should this stay within?",
    "affordable": "What approximate budget range defines affordable for your users or project?",
    "modern": "What visual references or style direction represent modern to you (e.g., minimal editorial, bold high-contrast, card-based SaaS)?",
    "secure": "What specific protections are required (e.g., encrypted login, role-based access, payment compliance, or audit logs)?",
    "scalable": "Roughly how many users, items, or monthly orders should the system support initially and in 12 months?",
    "easy": "Which user tasks should be simplest, and how many steps are acceptable?",
    "simple": "Which core capabilities should stay included, and what can be left out for version 1?",
    "user-friendly": "Are there specific accessibility needs, mobile priorities, or reference apps your users already like?",
    "many": "What approximate count or range should we plan for?",
    "lots of": "Could you estimate an approximate quantity or range?",
    "flexible": "Which exact options or rules need to be configurable without code changes?",
    "reliable": "Do you have uptime expectations, backup schedules, or failure-handling needs?",
    "best": "What measurable criteria matter most (e.g., speed, cost, ease of use, or conversion)?",
    "automated": "Which exact manual step should trigger automation and what should happen automatically?",
    "real-time": "Is instant live updating (sub-second) required, or is refreshing every few minutes acceptable?",
    "realtime": "Is instant live updating (sub-second) required, or is refreshing every few minutes acceptable?",
    "large": "What approximate volume, file size, or record count should we plan for?",
    "basic": "Which specific capabilities count as essential for your first release?",
    "advanced": "Which specific capabilities beyond the core flow are needed right away?",
    "nice": "Which concrete visual or functional qualities matter most to you?",
    "good": "What measurable result would make this feel successful to you?",
}

CONTRADICTION_RULES = [
    {
        "a_terms": ["contact seller", "contact the seller", "enquiry only", "no checkout", "no online purchase", "inquiry only"],
        "b_terms": ["shopping cart", "checkout", "online payment", "credit card", "add to cart", "direct purchase"],
        "note": "Earlier direction indicated enquiry/contact-based purchasing, while a newer statement mentions direct checkout or online payment. Please confirm which purchase model should apply.",
    },
    {
        "a_terms": ["no login", "no account", "guest only", "without accounts", "no registration"],
        "b_terms": ["order history", "saved addresses", "wishlist", "customer dashboard", "user profile", "login required"],
        "note": "Accountless browsing was mentioned alongside features that typically require customer accounts (such as order history or saved profiles). Please confirm whether optional or required accounts are needed.",
    },
    {
        "a_terms": ["no payment", "free only", "completely free", "no online payment"],
        "b_terms": ["stripe", "razorpay", "paypal", "upi", "card payment", "online payment", "subscription fee", "paid plan"],
        "note": "Both free/no-online-payment and online payment collection were mentioned. Please confirm whether digital payments are in scope.",
    },
    {
        "a_terms": ["cash on delivery only", "cod only", "only cash"],
        "b_terms": ["card", "upi", "stripe", "razorpay", "paypal", "online payment", "both payment"],
        "note": "Cash-on-delivery-only conflicts with accepting digital/online payments. Please confirm the exact payment methods.",
    },
    {
        "a_terms": ["mobile only", "app only", "only mobile app"],
        "b_terms": ["website only", "web only", "desktop browser only"],
        "note": "Platform preference changed between mobile-app-only and web-only. Please confirm which platforms are included in the first release.",
    },
]

# Phrases indicating the answer is already quantified rather than vague
QUANTIFIED_PATTERN = re.compile(
    r"\b\d+\s*(?:hour|hr|hrs|day|days|week|weeks|month|months|minute|min|mins|sec|second|seconds|"
    r"%|percent|rs|inr|usd|\$|€|£|user|users|item|items|product|products|order|orders|step|steps|ms|gb|mb)\b",
    re.IGNORECASE,
)


def detect_vague_terms(text: str) -> list[dict[str, str]]:
    """Detect vague, unmeasurable terms inside user text unless directly quantified nearby."""
    if not text:
        return []
    lower = text.lower()
    if QUANTIFIED_PATTERN.search(lower) and len(lower.split()) >= 3:
        # If the user specifically gave a number + unit (e.g. "within 24 hours"), reduce false positives
        # for speed terms like "fast"/"quick"
        has_time_quantifier = bool(
            re.search(r"\b\d+\s*(?:hour|hr|hrs|day|days|week|weeks|minute|min|mins|sec|second|seconds|ms)\b", lower)
        )
    else:
        has_time_quantifier = False

    hits: list[dict[str, str]] = []
    seen: set[str] = set()
    for term, prompt_hint in VAGUE_TERMS_MAP.items():
        if term in seen:
            continue
        pattern = r"\b" + re.escape(term) + r"\b"
        if re.search(pattern, lower):
            if term in ("fast", "quick", "soon") and has_time_quantifier:
                continue
            if term in ("cheap", "affordable") and re.search(r"(\$|₹|rs\.?|usd|inr|€|£)\s*\d+", lower):
                continue
            if term in ("many", "lots of", "large", "scalable") and re.search(
                r"\b\d[\d,]*\s*(?:user|users|item|items|product|products|order|orders)\b", lower
            ):
                continue
            seen.add(term)
            hits.append({"term": term, "clarification": prompt_hint})
    return hits


def detect_contradictions(
    new_text: str,
    previous_answers: list[str],
    confirmed_requirements: list[dict[str, Any]],
) -> Optional[str]:
    """Check whether new_text conflicts with earlier user statements or confirmed requirements."""
    if not new_text:
        return None
    new_lower = new_text.lower()
    prior_blob = " ".join(
        [a.lower() for a in previous_answers]
        + [
            f"{r.get('title', '')} {r.get('description', '')} {r.get('source_evidence') or ''}".lower()
            for r in confirmed_requirements
            if r.get("status") == "CONFIRMED"
        ]
    )
    if not prior_blob.strip():
        return None

    for rule in CONTRADICTION_RULES:
        a_in_prior = any(t in prior_blob for t in rule["a_terms"])
        b_in_new = any(t in new_lower for t in rule["b_terms"])
        b_in_prior = any(t in prior_blob for t in rule["b_terms"])
        a_in_new = any(t in new_lower for t in rule["a_terms"])
        if (a_in_prior and b_in_new) or (b_in_prior and a_in_new):
            return rule["note"]
    return None


def is_uncertainty_response(text: str, selected_option_id: Optional[str] = None) -> bool:
    """Detect whether the user wants an explanation or is unsure how to answer."""
    if selected_option_id and "unsure" in selected_option_id.lower():
        return True
    if not text:
        return False
    lower = text.strip().lower()
    triggers = [
        "not sure",
        "unsure",
        "explain",
        "don't know",
        "dont know",
        "no idea",
        "what does that mean",
        "what do you mean",
        "help me choose",
        "help me decide",
        "confused",
        "tell me more",
        "which one should",
        "what are the options",
    ]
    return any(t in lower for t in triggers)


def verify_evidence_quote(evidence: Optional[str], corpus: list[str]) -> Optional[str]:
    """Ensure source_evidence actually appears in real user text (never fabricated)."""
    if not evidence:
        return None
    cleaned = evidence.strip()
    if not cleaned:
        return None
    ev_lower = cleaned.lower()
    for text in corpus:
        if ev_lower in text.lower():
            return cleaned
    # Token overlap fallback: accept only if all substantial words appear verbatim in a single message
    ev_words = [w for w in re.findall(r"[a-z0-9]+", ev_lower) if len(w) > 2]
    if not ev_words:
        return None
    for text in corpus:
        t_lower = text.lower()
        if all(w in t_lower for w in ev_words):
            return text.strip()[:300]
    return None


def merge_requirements(
    existing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    user_corpus: list[str],
) -> list[dict[str, Any]]:
    """Safely merge extracted requirements while protecting status integrity."""
    by_key: dict[str, dict[str, Any]] = {
        r["req_key"]: dict(r) for r in existing if r.get("req_key")
    }

    for item in incoming:
        key = item.get("req_key")
        if not key:
            continue
        status = str(item.get("status", "MISSING")).upper()
        origin = str(item.get("origin", "user"))

        # CRITICAL SAFETY RULE: AI suggestions must NEVER auto-become CONFIRMED
        if origin == "ai_suggestion" and status == "CONFIRMED":
            status = "PENDING_CONFIRMATION"

        # Respect user's explicit prior decisions unless updated directly
        prior = by_key.get(key)
        if prior and prior.get("status") == "REJECTED":
            continue
        if prior and prior.get("origin") == "user_manual" and prior.get("status") == "CONFIRMED":
            continue

        evidence = verify_evidence_quote(item.get("source_evidence"), user_corpus)
        if status == "CONFIRMED" and not evidence and origin != "user_manual":
            # Downgrade ungrounded "confirmed" claims to PENDING_CONFIRMATION
            status = "PENDING_CONFIRMATION"
            origin = "ai_suggestion"

        record = {
            "req_key": key,
            "area": item.get("area") or (prior["area"] if prior else "General"),
            "title": item.get("title") or (prior["title"] if prior else key.replace("_", " ").title()),
            "description": item.get("description") or (prior["description"] if prior else ""),
            "status": status,
            "origin": origin,
            "source_evidence": evidence if status in ("CONFIRMED", "UNCLEAR") else None,
            "clarification_needed": item.get("clarification_needed"),
            "vague_terms": list(item.get("vague_terms") or []),
            "contradiction_note": item.get("contradiction_note"),
            "priority": item.get("priority") or (prior["priority"] if prior else "medium"),
        }
        if prior and prior.get("id"):
            record["id"] = prior["id"]
        by_key[key] = record

    return list(by_key.values())
