"""Dynamic, requirement-driven technology stack recommendation engine.

Strictly recommends technologies for the USER'S proposed project — never BriefReady's
internal stack, and never adds AI/ML, databases, or backends when not warranted.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from app.prompts.system_prompts import RECOMMEND_TECH_STACK_PROMPT
from app.services.llm_service import LLMUnavailableError, llm_service

logger = logging.getLogger(__name__)

ALLOWED_CATEGORIES = [
    "Frontend",
    "Backend",
    "Database",
    "AI/ML",
    "APIs and Integrations",
    "Authentication and Security",
    "Hosting and Deployment",
    "Additional Tools",
]

AI_TRIGGER_PATTERN = re.compile(
    r"\b(ai|artificial intelligence|machine learning|ml model|llm|gpt|gemini|chatbot|"
    r"recommendation engine|predictive|nlp|natural language|computer vision|image recognition|"
    r"voice assistant|speech-to-text|auto-classify|smart summary)\b",
    re.IGNORECASE,
)

REALTIME_TRIGGER_PATTERN = re.compile(
    r"\b(real[- ]?time|live chat|collaborat|whiteboard|multiplayer|instant sync|co-edit|"
    r"websocket|live tracking|live update|online presence|user presence|team chat|messaging app|slack)\b",
    re.IGNORECASE,
)


def _rec(
    rec_id: str,
    category: str,
    technology_name: str,
    purpose: str,
    reason: str,
    advantages: list[str],
    limitations: list[str],
    alternatives: list[dict[str, str]],
) -> dict[str, Any]:
    return {
        "id": rec_id,
        "category": category,
        "technology_name": technology_name,
        "purpose": purpose,
        "reason": reason,
        "advantages": advantages,
        "limitations": limitations,
        "alternatives": alternatives,
        "status": "PENDING_CONFIRMATION",
        "user_note": None,
        "origin": "ai_suggestion",
    }


def _project_needs_ai(blob: str) -> bool:
    """Only detect AI/ML requirements explicitly tied to the user's own product."""
    # Guard against generic phrases referencing BriefReady itself
    cleaned = blob.replace("briefready", "")
    return bool(AI_TRIGGER_PATTERN.search(cleaned))


def _project_is_static_portfolio(project: dict[str, Any], blob: str) -> bool:
    cat = (project.get("category") or "").lower()
    if not any(k in cat for k in ["portfolio", "showcase", "brochure", "landing"]):
        if not any(k in blob for k in ["static portfolio", "personal portfolio", "simple portfolio", "resume website", "brochure site"]):
            return False
    # If they explicitly want user logins, payments, CMS/admin dashboards, or dynamic databases, it's no longer purely static
    dynamic_signals = ["login", "user account", "online payment", "checkout", "subscription", "admin dashboard", "multi-user", "booking", "real-time"]
    return not any(sig in blob for sig in dynamic_signals)


def _project_is_realtime(project: dict[str, Any], blob: str) -> bool:
    cat = (project.get("category") or "").lower()
    return "real-time" in cat or "collaboration" in cat or bool(REALTIME_TRIGGER_PATTERN.search(blob))


def _build_deterministic_stack(
    project: dict[str, Any],
    requirements: list[dict[str, Any]],
    skipped_area_keys: list[str] | None = None,
) -> dict[str, Any]:
    skipped = set(skipped_area_keys or [])
    confirmed = [r for r in requirements if r.get("status") == "CONFIRMED"]
    # Build text corpus strictly from project idea + confirmed user statements (NOT AI suggestions)
    user_blob = " ".join(
        [
            str(project.get("initial_idea") or ""),
            str(project.get("category") or ""),
            str(project.get("domain") or ""),
            str(project.get("main_objective") or ""),
        ]
        + [
            f"{r.get('area', '')} {r.get('title', '')} {r.get('description', '')} {r.get('source_evidence') or ''}"
            for r in confirmed
            if r.get("origin") != "ai_suggestion"
        ]
    ).lower()

    cat = (project.get("category") or "").lower()
    is_ecommerce = "e-commerce" in cat or any(k in user_blob for k in ["e-commerce", "ecommerce", "online store", "online shop", "sell product"])
    is_booking = "booking" in cat or any(k in user_blob for k in ["booking", "appointment", "scheduling", "clinic", "salon"])
    is_marketplace = "marketplace" in cat
    is_realtime = _project_is_realtime(project, user_blob)
    is_static = _project_is_static_portfolio(project, user_blob) and not is_ecommerce and not is_booking and not is_realtime
    needs_ai = _project_needs_ai(user_blob)

    needs_payments = (
        "payment" not in skipped
        and any(k in user_blob for k in ["online payment", "both online", "stripe", "razorpay", "paypal", "upi", "card payment", "deposit", "subscription", "one-time payment"])
    )
    needs_enquiry_only = (
        is_ecommerce
        and ("shopping_cart" in skipped or any(k in user_blob for k in ["contact the seller", "by contacting", "enquiry only", "inquiry only"]))
        and not any(k in user_blob for k in ["direct", "checkout", "shopping cart"])
    )
    needs_auth = any(k in user_blob for k in ["account", "login", "sign up", "admin dashboard", "multiple roles", "permission", "staff dashboard", "require customer"])
    needs_email = any(k in user_blob for k in ["email confirmation", "email reminder", "email notification", "enquiry form", "contact form"])
    needs_sms = any(k in user_blob for k in ["sms", "whatsapp"])
    needs_mobile = any(k in user_blob for k in ["dedicated mobile app", "ios / android", "both web platform and mobile"])

    constraints: list[str] = []
    if is_static:
        constraints.append("Keep hosting lightweight and maintenance minimal")
    if needs_payments:
        constraints.append("Secure payment processing and compliance")
    if is_realtime:
        constraints.append("Low-latency live synchronization across concurrent users")
    if needs_auth:
        constraints.append("Protected accounts and role-based access control")
    if needs_mobile:
        constraints.append("Cross-platform mobile support (iOS & Android)")
    if not constraints:
        constraints.append("Responsive desktop and mobile usability")
        constraints.append("Easy deployment and maintainability")

    recs: list[dict[str, Any]] = []

    # ── CASE 1: SIMPLE STATIC PORTFOLIO / SHOWCASE ──
    if is_static:
        recs.append(
            _rec(
                "rec_frontend_static",
                "Frontend",
                "HTML, CSS & JavaScript (or React + Vite)",
                "Build fast, responsive showcase pages, project galleries, and contact section",
                "A static portfolio does not require heavy server infrastructure. Plain HTML/CSS/JS keeps things simplest, while React + Vite is ideal if you want reusable case-study components.",
                ["Instant page loads and strong search engine visibility", "Minimal hosting cost and very low maintenance"],
                ["Adding complex accounts or live dashboards later would require adding a backend"],
                [
                    {"name": "React + Vite + Tailwind CSS", "note": "Great if you prefer reusable UI components or plan to expand later"},
                    {"name": "Astro", "note": "Content-focused static framework with minimal browser JavaScript"},
                ],
            )
        )
        if any(k in user_blob for k in ["enquir", "contact", "form", "lead"]):
            recs.append(
                _rec(
                    "rec_form_integration",
                    "APIs and Integrations",
                    "Formspree (or Web3Forms)",
                    "Deliver contact and project enquiry form submissions straight to your email",
                    "Avoids building and maintaining a dedicated backend server just to send enquiry emails.",
                    ["Zero server maintenance", "Built-in spam protection"],
                    ["Free tiers limit monthly submission counts"],
                    [
                        {"name": "Netlify Forms", "note": "Built directly into Netlify hosting"},
                        {"name": "EmailJS", "note": "Send form emails directly from client-side code"},
                    ],
                )
            )
        recs.append(
            _rec(
                "rec_hosting_static",
                "Hosting and Deployment",
                "Netlify or Vercel (Static Hosting)",
                "Host files globally on a fast CDN with automatic HTTPS",
                "Purpose-built for lightweight static websites with effortless Git-based updates.",
                ["Generous free tier with SSL included", "Automatic deployments when content updates"],
                ["Not intended for long-running background server processes"],
                [
                    {"name": "Cloudflare Pages", "note": "Strong global CDN speed and unlimited static bandwidth"},
                    {"name": "GitHub Pages", "note": "Simple free option for basic personal portfolios"},
                ],
            )
        )
        return {
            "project_complexity": "Simple",
            "expected_scale": "Low-to-moderate visitor traffic (static content, no user accounts required)",
            "key_constraints": constraints,
            "summary": "Because this is a lightweight showcase site without accounts or transactions, a static frontend with lightweight CDN hosting keeps cost, complexity, and maintenance to a minimum.",
            "recommendations": recs,
            "note_about_scope": "Recommendations are strictly for your project and remain Pending Confirmation until approved.",
            "ai_mode": "fallback",
        }

    # ── CASE 2: E-COMMERCE (ENQUIRY-ONLY) ──
    if needs_enquiry_only:
        recs.append(
            _rec(
                "rec_frontend_catalogue",
                "Frontend",
                "Next.js (or React + Vite)",
                "Fast, mobile-friendly product catalogue and enquiry pages",
                "Search-friendly product pages help buyers discover items easily on phones and desktops without checkout overhead.",
                ["Strong SEO support for product listings", "Responsive gallery and filtering experience"],
                ["Next.js has a slightly steeper setup curve than plain static HTML"],
                [
                    {"name": "React + Vite", "note": "Simpler setup when server-side SEO is less critical"},
                    {"name": "Shopify Starter / Webflow", "note": "No-code visual option if minimal custom coding is preferred"},
                ],
            )
        )
        if needs_auth:
            recs.append(
                _rec(
                    "rec_backend_enquiry",
                    "Backend",
                    "Node.js (Express) or FastAPI",
                    "Serve product catalogue updates and save customer enquiries",
                    "Provides a lightweight API so your team can update products and track incoming leads securely.",
                    ["Simple to host and extend later if online checkout is added", "Clean REST API for admin updates"],
                    ["Requires hosting and basic database maintenance"],
                    [
                        {"name": "Supabase (Backend-as-a-Service)", "note": "Combines database, auth, and API with less custom server code"},
                        {"name": "Headless CMS (Sanity / Strapi)", "note": "Best if non-technical staff update product listings frequently"},
                    ],
                )
            )
            recs.append(
                _rec(
                    "rec_db_enquiry",
                    "Database",
                    "PostgreSQL",
                    "Store product listings, categories, and customer enquiry records",
                    "Reliable relational storage that handles catalogue filtering and lead history cleanly.",
                    ["Widely supported on managed cloud tiers", "Easy migration path if full orders are added later"],
                    ["Requires schema updates as fields evolve"],
                    [
                        {"name": "MySQL", "note": "Strong alternative with broad shared-hosting support"},
                        {"name": "SQLite (small single-site scale)", "note": "Zero setup for lightweight early launches"},
                    ],
                )
            )
            recs.append(
                _rec(
                    "rec_auth_enquiry",
                    "Authentication and Security",
                    "Secure Session / JWT Admin Login",
                    "Restrict product and lead management strictly to store admins",
                    "Protects pricing, inventory, and buyer enquiry details from unauthorized access.",
                    ["Industry-standard access protection", "Simple single-admin or staff role setup"],
                    ["Requires secure password hashing and HTTPS configuration"],
                    [
                        {"name": "Clerk / Auth0", "note": "Managed sign-in with ready-made UI and MFA"},
                    ],
                )
            )
        recs.append(
            _rec(
                "rec_api_enquiry",
                "APIs and Integrations",
                "Email Alert Service (Resend) & WhatsApp Click-to-Chat",
                "Notify the seller instantly when a buyer submits a product enquiry",
                "Ensures leads never go unnoticed without introducing complex checkout or payment systems.",
                ["Reliable delivery with simple setup", "Zero payment gateway fees or PCI complexity"],
                ["WhatsApp links rely on the buyer having WhatsApp installed"],
                [
                    {"name": "Formspree", "note": "Zero-code form-to-email option for static catalogues"},
                ],
            )
        )
        recs.append(
            _rec(
                "rec_hosting_enquiry",
                "Hosting and Deployment",
                "Vercel (Frontend) + Managed Platform (if backend used)",
                "Fast global delivery for product photos and reliable uptime",
                "Matches the lean enquiry-based model while keeping future expansion easy.",
                ["Fast image optimization and CDN caching", "Predictable starter pricing"],
                ["Separate hosts needed if custom backend is deployed separately"],
                [
                    {"name": "Netlify", "note": "Comparable static/Next.js hosting experience"},
                ],
            )
        )
        return {
            "project_complexity": "Simple to Moderate",
            "expected_scale": "Small-to-medium catalogue with lead-based buyer enquiries",
            "key_constraints": constraints,
            "summary": "Since customers enquire rather than check out online, the stack avoids unnecessary cart and payment-gateway complexity while keeping a smooth path open to add online purchasing later.",
            "recommendations": recs,
            "note_about_scope": "Recommendations are strictly for your project and remain Pending Confirmation until approved.",
            "ai_mode": "fallback",
        }

    # ── CASE 3: REAL-TIME COLLABORATION / LIVE APP ──
    if is_realtime:
        recs.append(
            _rec(
                "rec_frontend_rt",
                "Frontend",
                "React (or Next.js) + TypeScript",
                "Build responsive, interactive workspaces that update immediately without page refreshes",
                "Strong component state management and ecosystem support for live cursors, chat threads, and collaborative boards.",
                ["Smooth interactive UI updates", "Rich ecosystem of collaboration and editor libraries"],
                ["Requires thoughtful client state synchronization for offline/reconnect edge cases"],
                [
                    {"name": "Vue 3 + Pinia", "note": "Clean reactive alternative for teams preferring Vue"},
                    {"name": "SvelteKit", "note": "Lightweight reactivity with smaller bundle sizes"},
                ],
            )
        )
        recs.append(
            _rec(
                "rec_backend_rt",
                "Backend",
                "Node.js with Socket.IO (or WebSockets)",
                "Manage persistent live connections, rooms, and instant event broadcasting",
                "Event-driven architecture excels at keeping many concurrent users synchronized with low latency.",
                ["Built-in reconnection handling and room channels", "Low overhead for frequent small updates"],
                ["Requires stateful WebSocket hosting rather than plain serverless functions"],
                [
                    {"name": "FastAPI WebSockets", "note": "Strong choice if your team prefers Python"},
                    {"name": "Go (Fiber/Gorilla WebSocket)", "note": "Higher concurrency efficiency at large scale"},
                ],
            )
        )
        recs.append(
            _rec(
                "rec_rt_layer",
                "APIs and Integrations",
                "Redis Pub/Sub (for horizontal scaling)",
                "Synchronize live events across multiple server instances and track online presence",
                "When more than one server runs concurrently, Redis ensures users on different instances still receive instant updates.",
                ["Sub-millisecond message routing", "Works well for presence indicators and typing status"],
                ["Extra managed service to monitor once you scale beyond one server"],
                [
                    {"name": "Supabase Realtime", "note": "Managed real-time broadcast & presence without managing Redis"},
                    {"name": "Ably / Pusher", "note": "Fully managed WebSocket infrastructure with global edges"},
                ],
            )
        )
        recs.append(
            _rec(
                "rec_db_rt",
                "Database",
                "PostgreSQL",
                "Persist workspaces, user permissions, messages, and activity history durably",
                "Handles structured relationships and concurrent writes reliably alongside real-time caching.",
                ["Strong data consistency and transactional safety", "Supports JSON fields for flexible document metadata"],
                ["High-frequency ephemeral events should stay in Redis/memory rather than hitting disk"],
                [
                    {"name": "MongoDB", "note": "Flexible document storage for highly dynamic message or board schemas"},
                ],
            )
        )
        recs.append(
            _rec(
                "rec_auth_rt",
                "Authentication and Security",
                "JWT / OAuth 2.0 with Room-Level Authorization",
                "Verify user identities on both REST endpoints and WebSocket connections",
                "Real-time channels must enforce workspace membership so private messages or edits stay protected.",
                ["Secures both HTTP APIs and live socket handshakes", "Supports SSO / Google sign-in easily"],
                ["Token expiration and socket re-auth must be handled carefully"],
                [
                    {"name": "Clerk / Auth0", "note": "Managed auth with built-in organization & team roles"},
                ],
            )
        )
        recs.append(
            _rec(
                "rec_hosting_rt",
                "Hosting and Deployment",
                "Vercel (Frontend) + Railway / Render / Fly.io (WebSocket Backend)",
                "Host persistent real-time server processes alongside a fast frontend CDN",
                "Standard serverless-only hosting drops long-lived WebSocket connections, so a container-based backend host is needed.",
                ["Reliable persistent connections", "Straightforward managed PostgreSQL and Redis add-ons"],
                ["Always-on server tiers cost more than purely static hosting"],
                [
                    {"name": "AWS ECS / DigitalOcean App Platform", "note": "Greater infrastructure control as team traffic grows"},
                ],
            )
        )
        if needs_ai:
            recs.append(
                _rec(
                    "rec_ai_custom",
                    "AI/ML",
                    "LLM API Integration (e.g., Google Gemini or OpenAI API)",
                    "Power the intelligent assistance features requested for your product",
                    "Managed APIs deliver strong capabilities rapidly without needing custom model training.",
                    ["Fast integration and predictable usage-based pricing", "No GPU infrastructure to manage"],
                    ["Per-request latency and token costs scale with user activity"],
                    [
                        {"name": "Self-hosted open-weight models", "note": "Better only when strict on-premise data residency is mandatory"},
                    ],
                )
            )
        return {
            "project_complexity": "Complex",
            "expected_scale": "Concurrent active users requiring instant cross-device synchronization",
            "key_constraints": constraints,
            "summary": "Real-time collaboration requires persistent bi-directional communication (WebSockets/Socket.IO), reliable room-level authorization, and hosting that supports long-lived connections.",
            "recommendations": recs,
            "note_about_scope": "Recommendations are strictly for your project and remain Pending Confirmation until approved.",
            "ai_mode": "fallback",
        }

    # ── CASE 4: FULL-STACK E-COMMERCE / BOOKING / MARKETPLACE / SAAS / GENERAL ──
    if needs_mobile:
        recs.append(
            _rec(
                "rec_mobile_ui",
                "Frontend",
                "React Native (with Expo)",
                "Build iOS and Android apps from one shared codebase",
                "Reduces development time and cost compared to maintaining separate Swift and Kotlin apps.",
                ["Single codebase for both mobile platforms", "Fast iteration and app-store tooling"],
                ["Heavy custom native graphics may still require platform-specific modules"],
                [
                    {"name": "Flutter", "note": "Strong alternative with crisp custom UI rendering"},
                    {"name": "Progressive Web App (PWA)", "note": "Lightweight installable web option without app store fees"},
                ],
            )
        )
    else:
        recs.append(
            _rec(
                "rec_frontend_web",
                "Frontend",
                "Next.js (React) + Tailwind CSS" if (is_ecommerce or is_marketplace) else "React + Vite + Tailwind CSS",
                "Deliver responsive, fast interfaces across desktop and mobile browsers",
                (
                    "Next.js improves search engine indexing and page load speed for public product or listing pages."
                    if (is_ecommerce or is_marketplace)
                    else "React with Vite gives a fast, maintainable workspace for dashboards, forms, and interactive workflows."
                ),
                ["Responsive mobile-first layouts", "Large ecosystem of accessible UI components"],
                ["Requires JavaScript bundling and disciplined component structure"],
                [
                    {"name": "Vue 3 / Nuxt", "note": "Approachable alternative with clean single-file templates"},
                    {"name": "Shopify / WooCommerce", "note": "Faster managed route for standard retail stores"} if is_ecommerce else {"name": "Angular", "note": "Structured option suited to large enterprise teams"},
                ],
            )
        )

    backend_name = "Node.js (Express / NestJS)" if is_ecommerce or is_marketplace else "FastAPI (Python) or Node.js"
    recs.append(
        _rec(
            "rec_backend_api",
            "Backend",
            backend_name,
            "Handle business logic, API endpoints, orders/bookings, and admin operations",
            "Separates sensitive rules (pricing, availability, permissions) cleanly from the browser for reliability and security.",
            ["Clean REST API structure and strong library support", "Easy to test and connect to third-party services"],
            ["Requires server deployment and monitoring"],
            [
                {"name": "Django (Python)", "note": "Includes built-in admin panel and authentication out of the box"},
                {"name": "Supabase / Firebase", "note": "Managed backend that reduces boilerplate server code"},
            ],
        )
    )

    recs.append(
        _rec(
            "rec_database_rel",
            "Database",
            "PostgreSQL",
            "Store core records reliably (users, listings, orders/bookings, and statuses)",
            "Relational integrity ensures financial records, inventory counts, or booking slots remain consistent without duplicates.",
            ["ACID transactions prevent double-bookings and stock conflicts", "Strong indexing and reporting queries"],
            ["Schema migrations should be tracked as requirements evolve"],
            [
                {"name": "MySQL", "note": "Widely supported relational alternative with strong tooling"},
                {"name": "MongoDB", "note": "Consider only when record shapes vary heavily across items"},
            ],
        )
    )

    if needs_payments:
        recs.append(
            _rec(
                "rec_payments",
                "APIs and Integrations",
                "Razorpay or Stripe",
                "Process online payments, receipts, refunds, and webhook confirmations securely",
                "Offloading card and UPI handling to a certified gateway drastically lowers security and compliance risk.",
                ["Supports cards, wallets, UPI/bank options (region-dependent)", "Built-in test modes and webhook verification"],
                ["Transaction fees apply per successful order"],
                [
                    {"name": "PayPal", "note": "Widely trusted for international buyers"},
                    {"name": "Square", "note": "Strong option when combining online with in-person retail POS"},
                ],
            )
        )

    if needs_email or needs_sms:
        channel = "Resend (Email) + Twilio (SMS/WhatsApp)" if needs_sms else "Resend or SendGrid (Transactional Email)"
        recs.append(
            _rec(
                "rec_notifications",
                "APIs and Integrations",
                channel,
                "Send reliable confirmations, status updates, and reminders automatically",
                "Dedicated messaging providers avoid spam-folder delivery issues common with basic mail servers.",
                ["High inbox deliverability and event tracking", "Simple template integration"],
                ["Usage-based pricing applies for SMS/WhatsApp messages"],
                [
                    {"name": "Postmark", "note": "Known for fast, reliable transactional email delivery"},
                    {"name": "AWS SES", "note": "Very low cost at higher message volumes"},
                ],
            )
        )

    if is_ecommerce or is_marketplace:
        recs.append(
            _rec(
                "rec_storage_tools",
                "Additional Tools",
                "Cloudinary or Amazon S3 (Image & Media Storage)",
                "Store, resize, and deliver product images quickly on all screen sizes",
                "Keeping media outside the database keeps queries fast and speeds up mobile page loads.",
                ["Automatic image compression and CDN caching", "Simple secure upload APIs"],
                ["Storage and bandwidth grow with catalogue size"],
                [
                    {"name": "Cloudflare R2", "note": "Cost-effective S3-compatible storage with zero egress fees"},
                ],
            )
        )

    if needs_auth or is_booking or is_ecommerce or is_marketplace:
        recs.append(
            _rec(
                "rec_auth_sec",
                "Authentication and Security",
                "Role-Based Auth (JWT / HttpOnly Sessions) + HTTPS",
                "Protect customer accounts, staff workflows, and admin management routes",
                "Ensures sensitive data and management actions are restricted strictly to authorized roles.",
                ["Clear separation between customer, staff, and admin permissions", "Supports password reset and optional OAuth login"],
                ["Requires careful session handling and rate limiting on login routes"],
                [
                    {"name": "Clerk / Auth0", "note": "Managed login UI with built-in MFA and social sign-in"},
                    {"name": "Supabase Auth", "note": "Integrated seamlessly if using Supabase for database"},
                ],
            )
        )

    if needs_ai:
        recs.append(
            _rec(
                "rec_ai_project",
                "AI/ML",
                "Google Gemini API (or OpenAI API)",
                "Deliver the AI-powered capability requested inside your application",
                "Your project requirements explicitly call for intelligent features; managed APIs launch fastest with low operational overhead.",
                ["High capability without training custom models", "Pay-per-use scaling"],
                ["Requires API key protection and cost/rate guardrails"],
                [
                    {"name": "Open-weight model hosting", "note": "Consider when strict data isolation or offline inference is mandatory"},
                ],
            )
        )

    recs.append(
        _rec(
            "rec_hosting_fullstack",
            "Hosting and Deployment",
            "Vercel (Frontend) + Render or Railway (Backend & Database)",
            "Deploy frontend, API server, and managed database with automatic SSL and backups",
            "Low-ops cloud platforms let a small team ship quickly without manually managing Linux servers.",
            ["Git-connected deployments and preview URLs", "Managed PostgreSQL/MySQL with automated backups"],
            ["Higher traffic scales costs compared to self-managed VPS servers"],
            [
                {"name": "DigitalOcean App Platform", "note": "Predictable flat-tier pricing for growing apps"},
                {"name": "AWS (ECS / RDS / CloudFront)", "note": "Maximum control for larger production teams"},
            ],
        )
    )

    complexity = "Moderate to Complex" if (is_marketplace or (is_ecommerce and needs_payments)) else "Moderate"
    summary_parts = [f"Tailored for your {project.get('category', 'application')}"]
    if needs_payments:
        summary_parts.append("with secure payment gateway handling")
    if needs_auth:
        summary_parts.append("and role-based access")
    if not needs_ai:
        summary_parts.append("— omitting AI/ML tooling because your project does not require it")
    summary = " ".join(summary_parts) + "."

    return {
        "project_complexity": complexity,
        "expected_scale": "Early-stage production launch designed to scale cleanly as users and records grow",
        "key_constraints": constraints,
        "summary": summary,
        "recommendations": recs,
        "note_about_scope": "Recommendations are strictly for your project and remain Pending Confirmation until approved.",
        "ai_mode": "fallback",
    }


def _merge_preserving_decisions(
    new_recs: list[dict[str, Any]],
    existing_recs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Keep user's already-accepted, rejected, or modified decisions when regenerating."""
    existing_by_id = {r.get("id"): r for r in existing_recs if r.get("id")}
    existing_by_cat = {r.get("category"): r for r in existing_recs if r.get("status") != "PENDING_CONFIRMATION"}
    merged: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for item in new_recs:
        rid = item.get("id")
        if rid and rid in existing_by_id and existing_by_id[rid].get("status") != "PENDING_CONFIRMATION":
            merged.append(existing_by_id[rid])
            seen_ids.add(rid)
        elif item.get("category") in existing_by_cat and not rid in seen_ids:
            prior = existing_by_cat[item["category"]]
            if prior.get("id") not in seen_ids:
                merged.append(prior)
                seen_ids.add(prior["id"])
        else:
            # Force PENDING_CONFIRMATION — never auto-confirm AI suggestions
            item["status"] = "PENDING_CONFIRMATION"
            item["origin"] = "ai_suggestion"
            merged.append(item)
            if rid:
                seen_ids.add(rid)

    return merged


def generate_tech_stack(
    project: dict[str, Any],
    requirements: list[dict[str, Any]],
    skipped_area_keys: list[str] | None = None,
    existing_stack: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate dynamic, right-sized recommendations for the user's proposed project."""
    existing_recs = list((existing_stack or {}).get("recommendations") or [])

    confirmed = [r for r in requirements if r.get("status") == "CONFIRMED"]
    unclear = [r for r in requirements if r.get("status") == "UNCLEAR"]
    user_blob = " ".join(
        [str(project.get("initial_idea") or ""), str(project.get("main_objective") or "")]
        + [f"{r.get('title', '')} {r.get('description', '')} {r.get('source_evidence') or ''}" for r in confirmed if r.get("origin") != "ai_suggestion"]
    ).lower()
    needs_ai = _project_needs_ai(user_blob)

    result: dict[str, Any] | None = None
    ai_mode = "fallback"

    if llm_service.is_available:
        try:
            payload = {
                "project": {
                    "title": project.get("title"),
                    "initial_idea": project.get("initial_idea"),
                    "category": project.get("category"),
                    "domain": project.get("domain"),
                    "main_objective": project.get("main_objective"),
                    "potential_users": project.get("potential_users"),
                },
                "confirmed_requirements": [
                    {"area": r.get("area"), "title": r.get("title"), "description": r.get("description"), "source_evidence": r.get("source_evidence")}
                    for r in confirmed
                    if r.get("origin") != "ai_suggestion"
                ],
                "unclear_or_pending_constraints": [
                    {"area": r.get("area"), "title": r.get("title"), "note": r.get("clarification_needed")}
                    for r in unclear
                ],
                "skipped_area_keys": list(skipped_area_keys or []),
                "project_explicitly_requests_ai": needs_ai,
            }
            data = llm_service.generate_json(
                system_prompt=RECOMMEND_TECH_STACK_PROMPT,
                user_payload=payload,
                required_keys=["project_complexity", "summary", "recommendations"],
                temperature=0.25,
            )
            cleaned_recs = []
            for idx, r in enumerate(data.get("recommendations") or []):
                if not isinstance(r, dict) or not r.get("technology_name"):
                    continue
                cat_name = r.get("category", "Additional Tools")
                # Hard guardrail: never leak AI/ML recommendation when user's project doesn't need AI/ML
                if cat_name == "AI/ML" and not needs_ai:
                    continue
                if cat_name not in ALLOWED_CATEGORIES:
                    cat_name = "Additional Tools"
                cleaned_recs.append(
                    {
                        "id": str(r.get("id") or f"rec_{cat_name.lower().replace(' ', '_').replace('/', '_')}_{idx}"),
                        "category": cat_name,
                        "technology_name": str(r["technology_name"]).strip(),
                        "purpose": str(r.get("purpose") or "").strip(),
                        "reason": str(r.get("reason") or "").strip(),
                        "advantages": [str(a) for a in (r.get("advantages") or []) if a],
                        "limitations": [str(l) for l in (r.get("limitations") or []) if l],
                        "alternatives": [
                            {"name": str(a.get("name", "")), "note": str(a.get("note", ""))}
                            for a in (r.get("alternatives") or [])
                            if isinstance(a, dict) and a.get("name")
                        ],
                        "status": "PENDING_CONFIRMATION",
                        "user_note": None,
                        "origin": "ai_suggestion",
                    }
                )
            if cleaned_recs:
                result = {
                    "project_complexity": str(data.get("project_complexity") or "Moderate"),
                    "expected_scale": str(data.get("expected_scale") or "To be confirmed"),
                    "key_constraints": [str(c) for c in (data.get("key_constraints") or []) if c],
                    "summary": str(data.get("summary") or ""),
                    "recommendations": cleaned_recs,
                    "note_about_scope": "Recommendations are strictly for your project and remain Pending Confirmation until approved.",
                    "ai_mode": "gemini",
                }
                ai_mode = "gemini"
        except LLMUnavailableError as exc:
            logger.warning("Tech stack recommendation falling back: %s", exc)

    if result is None:
        result = _build_deterministic_stack(project, requirements, skipped_area_keys)
        ai_mode = "fallback"

    result["recommendations"] = _merge_preserving_decisions(result["recommendations"], existing_recs)
    result["ai_mode"] = ai_mode
    return result
