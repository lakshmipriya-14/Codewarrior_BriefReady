"""Adaptive rule-based discovery engine used when Gemini API credentials are unavailable."""

from __future__ import annotations

import re
from typing import Any, Optional

from app.services.requirement_analyzer import (
    detect_contradictions,
    detect_vague_terms,
    is_uncertainty_response,
)

UNSOLD_HELP_OPTION = {
    "id": "opt_unsure",
    "label": "Not sure. Explain the options.",
    "short_description": "See a clear plain-language breakdown before deciding.",
    "is_help_option": True,
}


def _classify_project_type(idea: str) -> str:
    lower = idea.lower()
    if any(k in lower for k in ["e-commerce", "ecommerce", "online store", "online shop", "sell product", "web store", "shopping", "boutique", "merch"]):
        return "ecommerce"
    if any(k in lower for k in ["real-time", "realtime", "collaboration", "collaborative", "live chat", "whiteboard", "co-edit", "team chat", "messaging app", "live tracking"]):
        return "realtime"
    if any(k in lower for k in ["book", "booking", "appointment", "clinic", "salon", "hotel", "reservation", "schedule", "dentist", "doctor", "spa"]):
        return "booking"
    if any(k in lower for k in ["marketplace", "multi-vendor", "buyers and sellers", "two-sided", "freelance platform", "rent out"]):
        return "marketplace"
    if any(k in lower for k in ["portfolio", "showcase", "personal site", "agency website", "company website", "brochure", "landing page"]):
        return "portfolio"
    if any(k in lower for k in ["saas", "dashboard", "management system", "crm", "inventory", "tracker", "internal tool", "analytics", "portal", "lms", "course"]):
        return "saas"
    if any(k in lower for k in ["blog", "news", "magazine", "community", "forum", "content", "social"]):
        return "content"
    return "general"


def understand_project(initial_idea: str) -> dict[str, Any]:
    ptype = _classify_project_type(initial_idea)
    templates = {
        "ecommerce": {
            "title": "Online Store & E-Commerce Platform",
            "category": "E-Commerce",
            "domain": "Retail & Commerce",
            "main_objective": f"Enable visitors to browse offerings and act on purchases based on your initial goal: \"{initial_idea.strip()}\"",
            "potential_users": ["Shoppers / Customers", "Store Owner / Admin", "Fulfillment Staff (if applicable)"],
        },
        "realtime": {
            "title": "Real-Time Collaboration Platform",
            "category": "Real-Time Collaboration App",
            "domain": "Team Productivity & Communication",
            "main_objective": f"Allow multiple users to collaborate and see updates instantaneously around your goal: \"{initial_idea.strip()}\"",
            "potential_users": ["Team Members / Collaborators", "Workspace Owners / Leads", "System Administrator"],
        },
        "booking": {
            "title": "Online Booking & Scheduling Platform",
            "category": "Booking Platform",
            "domain": "Services & Scheduling",
            "main_objective": f"Allow clients to check availability and arrange bookings around your goal: \"{initial_idea.strip()}\"",
            "potential_users": ["Clients / Customers", "Service Providers / Staff", "Business Administrator"],
        },
        "marketplace": {
            "title": "Multi-Party Marketplace Platform",
            "category": "Marketplace",
            "domain": "Two-Sided Commerce",
            "main_objective": f"Connect multiple sellers and buyers smoothly based on your goal: \"{initial_idea.strip()}\"",
            "potential_users": ["Buyers", "Independent Sellers / Vendors", "Platform Moderator / Admin"],
        },
        "portfolio": {
            "title": "Showcase & Inquiry Website",
            "category": "Portfolio / Showcase Website",
            "domain": "Brand & Presence",
            "main_objective": f"Present work, credibility, and contact options clearly based on your goal: \"{initial_idea.strip()}\"",
            "potential_users": ["Prospective Clients / Visitors", "Site Owner / Editor"],
        },
        "saas": {
            "title": "Web Application & Management Platform",
            "category": "SaaS / Web Application",
            "domain": "Productivity & Operations",
            "main_objective": f"Streamline core workflows and data visibility based on your goal: \"{initial_idea.strip()}\"",
            "potential_users": ["Primary End Users", "Team Managers", "System Administrator"],
        },
        "content": {
            "title": "Content & Publishing Platform",
            "category": "Content Platform",
            "domain": "Media & Community",
            "main_objective": f"Publish, organize, and share content effectively based on your goal: \"{initial_idea.strip()}\"",
            "potential_users": ["Readers / Audience", "Authors / Contributors", "Editorial Admin"],
        },
        "general": {
            "title": "Custom Digital Product",
            "category": "Custom Web / Software Application",
            "domain": "To be confirmed",
            "main_objective": f"Deliver a clear, structured digital solution for: \"{initial_idea.strip()}\"",
            "potential_users": ["Primary Users", "Administrator / Operator"],
        },
    }
    meta = templates[ptype]
    summary = (
        f"I understand you want to build a **{meta['category']}** focused on **{meta['domain']}**. "
        f"I have outlined the key areas worth exploring below — these are discovery topics, not confirmed features yet. "
        f"We will walk through one clear decision at a time."
    )
    return {**meta, "project_type": ptype, "summary_message": summary}


def identify_requirement_areas(project_type: str) -> list[dict[str, Any]]:
    areas_by_type: dict[str, list[dict[str, Any]]] = {
        "ecommerce": [
            {"key": "purchase_model", "name": "Purchase Flow", "description": "How customers buy or inquire about products.", "priority": "high"},
            {"key": "product_catalogue", "name": "Product Catalogue", "description": "How products, categories, variants, and stock are presented.", "priority": "high"},
            {"key": "customer_accounts", "name": "Customer Accounts", "description": "Whether shoppers need accounts or can proceed as guests.", "priority": "medium"},
            {"key": "shopping_cart", "name": "Shopping Cart & Checkout", "description": "Selecting multiple items, applying coupons, and placing orders.", "priority": "high"},
            {"key": "payment", "name": "Payments", "description": "Accepted payment methods and billing confirmation.", "priority": "high"},
            {"key": "delivery", "name": "Delivery & Fulfillment", "description": "Shipping zones, speeds, pickup, and fees.", "priority": "high"},
            {"key": "order_management", "name": "Order Management & Returns", "description": "Order updates, cancellations, and return policies.", "priority": "medium"},
            {"key": "seller_enquiry", "name": "Enquiry & Contact Flow", "description": "How buyers submit product inquiries and reach the seller.", "priority": "high"},
            {"key": "admin_functionality", "name": "Admin & Store Management", "description": "Adding products, managing orders or leads, and viewing reports.", "priority": "high"},
            {"key": "content_management", "name": "Content & Brand Pages", "description": "About, FAQ, policies, and editable promotional sections.", "priority": "low"},
        ],
        "realtime": [
            {"key": "collab_type", "name": "Live Collaboration Model", "description": "Whether users edit shared docs/boards, exchange messages, or track live events.", "priority": "high"},
            {"key": "concurrency_scale", "name": "Expected Concurrent Users", "description": "Typical number of people collaborating inside a single workspace at once.", "priority": "high"},
            {"key": "user_roles", "name": "Workspaces & Permissions", "description": "Invite rules, private rooms, viewer vs. editor permissions.", "priority": "high"},
            {"key": "persistence_history", "name": "History & Offline Access", "description": "Saving message/version history and reconnecting smoothly.", "priority": "medium"},
            {"key": "notifications", "name": "Presence & Alerts", "description": "Online indicators, mentions, and email/push alerts.", "priority": "medium"},
            {"key": "admin_functionality", "name": "Moderation & Admin Controls", "description": "Managing teams, access, and reported content.", "priority": "medium"},
        ],
        "booking": [
            {"key": "booking_flow", "name": "Booking Model", "description": "Instant confirmation vs. request-and-approve scheduling.", "priority": "high"},
            {"key": "services_catalog", "name": "Services & Availability", "description": "Service listings, durations, staff calendars, and buffer rules.", "priority": "high"},
            {"key": "payment", "name": "Payments & Deposits", "description": "Pay online in advance, deposit only, or pay in person.", "priority": "high"},
            {"key": "customer_accounts", "name": "Client Accounts & History", "description": "Whether clients log in to manage or reschedule bookings.", "priority": "medium"},
            {"key": "notifications", "name": "Reminders & Notifications", "description": "Confirmation messages, SMS/email reminders, and cancellations.", "priority": "medium"},
            {"key": "admin_functionality", "name": "Admin & Calendar Management", "description": "Staff dashboard for blocking time and tracking schedules.", "priority": "high"},
            {"key": "policies", "name": "Cancellation & Rescheduling Rules", "description": "Cutoff windows and refund conditions.", "priority": "medium"},
        ],
        "marketplace": [
            {"key": "purchase_model", "name": "Transaction Model", "description": "Direct checkout on the platform vs. buyer-seller messaging.", "priority": "high"},
            {"key": "vendor_onboarding", "name": "Seller Onboarding & Listings", "description": "How vendors sign up, submit listings, and get approved.", "priority": "high"},
            {"key": "payment", "name": "Payments & Payouts", "description": "Commission splits, escrow timing, and seller payouts.", "priority": "high"},
            {"key": "search_discovery", "name": "Search & Filtering", "description": "How buyers discover listings by location, category, or price.", "priority": "high"},
            {"key": "trust_safety", "name": "Reviews & Moderation", "description": "Ratings, dispute handling, and admin review tools.", "priority": "medium"},
            {"key": "admin_functionality", "name": "Platform Administration", "description": "User management, reporting, and policy controls.", "priority": "high"},
        ],
        "portfolio": [
            {"key": "goal_conversion", "name": "Primary Visitor Action", "description": "Whether visitors submit inquiries, book calls, or download work.", "priority": "high"},
            {"key": "content_sections", "name": "Showcase & Case Studies", "description": "Projects, galleries, services, and testimonials.", "priority": "high"},
            {"key": "content_management", "name": "Content Editing", "description": "Self-service updates via a simple admin panel vs. static pages.", "priority": "medium"},
            {"key": "enquiry_flow", "name": "Contact & Lead Capture", "description": "Forms, email routing, and response expectations.", "priority": "high"},
            {"key": "brand_design", "name": "Visual & Device Priorities", "description": "Responsive experience, performance targets, and brand style.", "priority": "medium"},
        ],
        "saas": [
            {"key": "core_workflow", "name": "Core User Workflow", "description": "The primary task users complete inside the application.", "priority": "high"},
            {"key": "user_roles", "name": "User Roles & Access", "description": "Different permissions for members, managers, and admins.", "priority": "high"},
            {"key": "pricing_access", "name": "Monetization & Plans", "description": "Free access, team subscriptions, or internal-only use.", "priority": "medium"},
            {"key": "integrations", "name": "Integrations & Data Import", "description": "Connections to existing tools, CSV imports, or notifications.", "priority": "medium"},
            {"key": "reporting", "name": "Dashboards & Reports", "description": "Key metrics, filters, and export needs.", "priority": "medium"},
            {"key": "admin_functionality", "name": "Admin Controls", "description": "User administration, billing, and configuration.", "priority": "high"},
        ],
        "content": [
            {"key": "content_types", "name": "Content Types & Publishing", "description": "Articles, media, categories, and editorial workflow.", "priority": "high"},
            {"key": "user_roles", "name": "Contributor & Reader Access", "description": "Who can write, review, comment, or subscribe.", "priority": "high"},
            {"key": "monetization", "name": "Monetization", "description": "Free public access, memberships, or sponsorships.", "priority": "medium"},
            {"key": "search_discovery", "name": "Discovery & Navigation", "description": "Search, tags, newsletters, and featured sections.", "priority": "medium"},
            {"key": "admin_functionality", "name": "Editorial Admin Panel", "description": "Drafting, scheduling, and moderation controls.", "priority": "high"},
        ],
        "general": [
            {"key": "core_workflow", "name": "Core User Journey", "description": "The main action users should accomplish from start to finish.", "priority": "high"},
            {"key": "user_roles", "name": "Users & Access", "description": "Who uses the product and whether logins are required.", "priority": "high"},
            {"key": "monetization", "name": "Transactions or Payments", "description": "Whether money changes hands inside the product.", "priority": "medium"},
            {"key": "notifications", "name": "Communication & Updates", "description": "Forms, alerts, email, or messaging needs.", "priority": "medium"},
            {"key": "admin_functionality", "name": "Management & Admin Tools", "description": "How you manage records, content, and settings.", "priority": "high"},
            {"key": "platform_scope", "name": "Platform & Launch Scope", "description": "Web, mobile, key integrations, and first-release boundaries.", "priority": "medium"},
        ],
    }
    return areas_by_type.get(project_type, areas_by_type["general"])


# Adaptive Question Bank with explicit branch conditions
def _build_question_catalog(project_type: str) -> list[dict[str, Any]]:
    if project_type == "ecommerce":
        return [
            {
                "question_id": "q_ecom_purchase_model",
                "topic_key": "purchase_model",
                "area": "Purchase Flow",
                "question_text": "How should customers purchase products?",
                "why_it_matters": "Direct online checkout requires a cart, order flow, and payment handling. Seller enquiries are much simpler to launch and focus on lead capture and messaging.",
                "options": [
                    {"id": "opt_direct", "label": "Directly through the website", "short_description": "Customers add items to a cart and place orders online.", "is_help_option": False},
                    {"id": "opt_enquiry", "label": "By contacting the seller", "short_description": "Customers browse products and submit an enquiry or message.", "is_help_option": False},
                    {"id": "opt_hybrid", "label": "Both depending on the product", "short_description": "Standard items sell online; custom items take enquiries.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            {
                "question_id": "q_ecom_catalogue_scope",
                "topic_key": "product_catalogue",
                "area": "Product Catalogue",
                "question_text": "What kind of products will you list, and do they have variations (like size, color, or custom options)?",
                "why_it_matters": "Product variations affect how inventory is tracked, how product pages look, and how filters or search should work.",
                "options": [
                    {"id": "opt_simple_items", "label": "Single-variant items", "short_description": "One fixed price and description per item.", "is_help_option": False},
                    {"id": "opt_variants", "label": "Items with sizes, colors, or options", "short_description": "Multiple variations with separate pricing or stock.", "is_help_option": False},
                    {"id": "opt_digital", "label": "Digital products or downloads", "short_description": "Files, licenses, or services with no physical shipping.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            # DIRECT PURCHASE BRANCH
            {
                "question_id": "q_ecom_payment",
                "topic_key": "payment",
                "area": "Payments",
                "question_text": "How should customers pay for their orders?",
                "why_it_matters": "Online payment requires connecting a payment gateway and handling failed transactions. Cash on delivery requires order confirmation and delivery handling.",
                "options": [
                    {"id": "opt_online", "label": "Online payment", "short_description": "Cards, UPI, wallets, or bank transfers at checkout.", "is_help_option": False},
                    {"id": "opt_cod", "label": "Cash on delivery", "short_description": "Customers pay when the order arrives.", "is_help_option": False},
                    {"id": "opt_both_pay", "label": "Both online and cash on delivery", "short_description": "Give customers the choice at checkout.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "direct_purchase",
            },
            {
                "question_id": "q_ecom_delivery",
                "topic_key": "delivery",
                "area": "Delivery & Fulfillment",
                "question_text": "How will products reach customers, and what delivery timeframe should be promised?",
                "why_it_matters": "Clear delivery rules prevent checkout surprises and determine whether courier tracking, shipping zones, or local pickup options need to be built.",
                "options": [
                    {"id": "opt_courier", "label": "Standard shipping (e.g., 3–7 business days)", "short_description": "Nationwide or regional courier delivery.", "is_help_option": False},
                    {"id": "opt_local", "label": "Local delivery within 24–48 hours", "short_description": "Same-city or nearby delivery zones.", "is_help_option": False},
                    {"id": "opt_pickup", "label": "Store pickup only", "short_description": "Customers collect orders from your location.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "direct_purchase",
            },
            {
                "question_id": "q_ecom_cart_accounts",
                "topic_key": "customer_accounts",
                "area": "Customer Accounts",
                "question_text": "Should shoppers be able to check out as guests, or do they need to create an account?",
                "why_it_matters": "Requiring accounts can add friction for first-time buyers, while accounts unlock saved addresses, order history, and repeat-order convenience.",
                "options": [
                    {"id": "opt_guest_and_account", "label": "Allow guest checkout + optional accounts", "short_description": "Fast first purchase with optional saved history.", "is_help_option": False},
                    {"id": "opt_account_required", "label": "Require customer accounts", "short_description": "Every shopper signs up before checking out.", "is_help_option": False},
                    {"id": "opt_guest_only", "label": "Guest checkout only", "short_description": "No logins or customer profiles needed.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "direct_purchase",
            },
            {
                "question_id": "q_ecom_returns",
                "topic_key": "order_management",
                "area": "Order Management & Returns",
                "question_text": "Do you need built-in order cancellation, return, or refund requests?",
                "why_it_matters": "Defining return rules early shapes customer expectations, order statuses, and the effort needed inside the admin dashboard.",
                "options": [
                    {"id": "opt_returns_yes", "label": "Yes, self-service cancellation & return requests", "short_description": "Customers can submit requests within a return window.", "is_help_option": False},
                    {"id": "opt_returns_manual", "label": "Handle manually via email or support", "short_description": "Customers contact you directly for changes or refunds.", "is_help_option": False},
                    {"id": "opt_no_returns", "label": "No returns (final sale items)", "short_description": "Clearly state non-returnable policy at checkout.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "direct_purchase",
            },
            # SELLER ENQUIRY BRANCH
            {
                "question_id": "q_ecom_enquiry_channel",
                "topic_key": "seller_enquiry",
                "area": "Enquiry & Contact Flow",
                "question_text": "How should buyers contact the seller when they are interested in a product?",
                "why_it_matters": "Choosing the right enquiry channel ensures leads reach you reliably and defines whether we build a structured quote form, WhatsApp/chat handoff, or both.",
                "options": [
                    {"id": "opt_enquiry_form", "label": "Structured product enquiry form", "short_description": "Captures buyer name, phone/email, quantity, and message.", "is_help_option": False},
                    {"id": "opt_whatsapp_phone", "label": "Direct phone or WhatsApp link", "short_description": "One-tap handoff with product name pre-filled.", "is_help_option": False},
                    {"id": "opt_both_enquiry", "label": "Both an enquiry form and direct contact button", "short_description": "Captures leads in the site while allowing instant chat.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "seller_enquiry",
            },
            {
                "question_id": "q_ecom_enquiry_details",
                "topic_key": "enquiry_communication",
                "area": "Enquiry & Contact Flow",
                "question_text": "What details do you need from buyers before responding, and how fast do you plan to reply?",
                "why_it_matters": "Collecting the right details up front saves back-and-forth emails, and a clear reply expectation builds trust with prospective buyers.",
                "options": [
                    {"id": "opt_basic_lead", "label": "Name, contact info, quantity & message", "short_description": "Simple form; target reply within 24 hours.", "is_help_option": False},
                    {"id": "opt_quote_spec", "label": "Custom specifications, budget & delivery city", "short_description": "Detailed quote form for tailored or bulk orders.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "seller_enquiry",
            },
            # SHARED ADMIN & CONTENT
            {
                "question_id": "q_ecom_admin",
                "topic_key": "admin_functionality",
                "area": "Admin & Store Management",
                "question_text": "Who will add or update products, and do you need a private admin dashboard?",
                "why_it_matters": "An admin dashboard lets your team update prices, stock, and orders without asking a developer every time something changes.",
                "options": [
                    {"id": "opt_admin_yes", "label": "Yes, a private admin dashboard", "short_description": "Manage products, prices, inventory, and orders/enquiries.", "is_help_option": False},
                    {"id": "opt_admin_basic", "label": "Lightweight listing updater", "short_description": "Add or edit products only; manage orders externally.", "is_help_option": False},
                    {"id": "opt_admin_dev", "label": "Developer will update it for now", "short_description": "Lowest initial cost; no login dashboard in version 1.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
        ]

    if project_type == "realtime":
        return [
            {
                "question_id": "q_rt_collab_type",
                "topic_key": "collab_type",
                "area": "Live Collaboration Model",
                "question_text": "What kind of live collaboration happens inside your app?",
                "why_it_matters": "Chat threads, shared documents, and live boards each rely on different real-time sync patterns and storage needs.",
                "options": [
                    {"id": "opt_rt_chat", "label": "Team chat & instant messaging", "short_description": "Channels, direct messages, and typing/online indicators.", "is_help_option": False},
                    {"id": "opt_rt_docs", "label": "Shared document or board editing", "short_description": "Multiple people updating the same item at once.", "is_help_option": False},
                    {"id": "opt_rt_tracking", "label": "Live status & activity feeds", "short_description": "Instant updates pushed to dashboards as events happen.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            {
                "question_id": "q_rt_scale",
                "topic_key": "concurrency_scale",
                "area": "Expected Concurrent Users",
                "question_text": "Roughly how many users might be active in the same workspace at the same time?",
                "why_it_matters": "Small rooms (under 50 people) run efficiently on a single server, while larger live sessions require pub/sub scaling.",
                "options": [
                    {"id": "opt_rt_small", "label": "Up to 50 users per room", "short_description": "Ideal for small teams and early launches.", "is_help_option": False},
                    {"id": "opt_rt_medium", "label": "50 to 500 concurrent users", "short_description": "Growing teams or live community rooms.", "is_help_option": False},
                    {"id": "opt_rt_large", "label": "500+ concurrent users", "short_description": "Requires horizontal scaling and managed pub/sub.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            {
                "question_id": "q_rt_roles",
                "topic_key": "user_roles",
                "area": "Workspaces & Permissions",
                "question_text": "How should access and permissions work inside each workspace?",
                "why_it_matters": "Enforcing room-level permissions protects private discussions and controls who can edit or delete shared content.",
                "options": [
                    {"id": "opt_rt_open_team", "label": "Workspace members with equal access", "short_description": "Invited members can view and edit together.", "is_help_option": False},
                    {"id": "opt_rt_rbac", "label": "Roles (Owner, Editor, Viewer)", "short_description": "Read-only guests alongside editors and admins.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            {
                "question_id": "q_rt_history",
                "topic_key": "persistence_history",
                "area": "History & Offline Access",
                "question_text": "Do users need searchable history or past version snapshots?",
                "why_it_matters": "Keeping full activity history influences database storage and backup expectations.",
                "options": [
                    {"id": "opt_rt_hist_yes", "label": "Yes, save full message/activity history", "short_description": "Users can review and search earlier updates.", "is_help_option": False},
                    {"id": "opt_rt_hist_light", "label": "Only current state (minimal history)", "short_description": "Lower storage cost and faster initial build.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
        ]

    if project_type == "booking":
        return [
            {
                "question_id": "q_book_flow",
                "topic_key": "booking_flow",
                "area": "Booking Model",
                "question_text": "Should bookings be confirmed immediately, or approved manually by your team?",
                "why_it_matters": "Instant booking needs real-time slot locking to prevent double bookings, while request-and-approve works better when staff must verify availability first.",
                "options": [
                    {"id": "opt_instant", "label": "Instant confirmation", "short_description": "Clients pick an open slot and it is booked automatically.", "is_help_option": False},
                    {"id": "opt_approval", "label": "Request and manual approval", "short_description": "Team reviews requests and confirms via email or phone.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            {
                "question_id": "q_book_payment",
                "topic_key": "payment",
                "area": "Payments & Deposits",
                "question_text": "Do clients need to pay online when booking?",
                "why_it_matters": "Collecting a payment or deposit reduces no-shows but adds payment gateway setup and refund handling.",
                "options": [
                    {"id": "opt_full_online", "label": "Full payment online", "short_description": "Pay up front to confirm the slot.", "is_help_option": False},
                    {"id": "opt_deposit", "label": "Small deposit online", "short_description": "Pay remaining balance in person.", "is_help_option": False},
                    {"id": "opt_pay_later", "label": "Pay in person (no online payment)", "short_description": "No payment gateway required in version 1.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            {
                "question_id": "q_book_reminders",
                "topic_key": "notifications",
                "area": "Reminders & Notifications",
                "question_text": "How should clients receive booking confirmations and reminders?",
                "why_it_matters": "Automated reminders cut missed appointments, and choosing email vs. SMS affects ongoing messaging costs.",
                "options": [
                    {"id": "opt_email", "label": "Email confirmations & reminders", "short_description": "Low cost and includes calendar invite.", "is_help_option": False},
                    {"id": "opt_email_sms", "label": "Both email and SMS/WhatsApp reminders", "short_description": "Higher open rates; requires messaging service.", "is_help_option": False},
                    {"id": "opt_manual", "label": "Manual confirmation by staff", "short_description": "Simplest launch without automated reminders.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
            {
                "question_id": "q_book_admin",
                "topic_key": "admin_functionality",
                "area": "Admin & Calendar Management",
                "question_text": "Will one schedule be managed, or separate calendars for multiple staff members?",
                "why_it_matters": "Supporting multiple staff calendars adds role logins, individual working hours, and resource conflict prevention.",
                "options": [
                    {"id": "opt_single_cal", "label": "One shared schedule", "short_description": "Single team calendar.", "is_help_option": False},
                    {"id": "opt_multi_cal", "label": "Multiple staff or rooms", "short_description": "Separate schedules and availability rules.", "is_help_option": False},
                    UNSOLD_HELP_OPTION,
                ],
                "condition": "always",
            },
        ]

    # General / SaaS / Marketplace / Portfolio / Content adaptive questions
    return [
        {
            "question_id": "q_gen_core_action",
            "topic_key": "core_workflow",
            "area": "Core User Journey",
            "question_text": "What is the single most important action a visitor or user should complete first?",
            "why_it_matters": "Pinning down the primary outcome keeps the first version focused and makes navigation, testing, and acceptance criteria clear.",
            "options": [
                {"id": "opt_submit_inquiry", "label": "Submit a request or enquiry", "short_description": "Lead capture, form, or message workflow.", "is_help_option": False},
                {"id": "opt_manage_data", "label": "Sign in and manage records or tasks", "short_description": "Dashboards, tracking, and collaboration.", "is_help_option": False},
                {"id": "opt_browse_consume", "label": "Browse content, listings, or showcases", "short_description": "Public discovery with search or categories.", "is_help_option": False},
                {"id": "opt_transact", "label": "Purchase or subscribe online", "short_description": "Paid orders, bookings, or memberships.", "is_help_option": False},
                UNSOLD_HELP_OPTION,
            ],
            "condition": "always",
        },
        {
            "question_id": "q_gen_accounts",
            "topic_key": "user_roles",
            "area": "Users & Access",
            "question_text": "Do users need to log in, and will there be different permission levels (like member vs. admin)?",
            "why_it_matters": "Authentication and role permissions shape security, database design, and how many screens need to be built.",
            "options": [
                {"id": "opt_no_login", "label": "Public site (only admin logs in)", "short_description": "Visitors browse freely without registering.", "is_help_option": False},
                {"id": "opt_single_role", "label": "User accounts with one standard role", "short_description": "Users sign in to access their own items.", "is_help_option": False},
                {"id": "opt_multi_role", "label": "Multiple roles (e.g., user, manager, admin)", "short_description": "Different dashboards and permissions per role.", "is_help_option": False},
                UNSOLD_HELP_OPTION,
            ],
            "condition": "always",
        },
        {
            "question_id": "q_gen_payments",
            "topic_key": "monetization",
            "area": "Transactions or Payments",
            "question_text": "Will users pay money directly inside the platform?",
            "why_it_matters": "Online payments introduce gateway integration, receipts, tax/invoice rules, and refund policies.",
            "options": [
                {"id": "opt_pay_no", "label": "No online payments in version 1", "short_description": "Free access or offline invoicing.", "is_help_option": False},
                {"id": "opt_pay_once", "label": "One-time payments", "short_description": "Pay per order, booking, or download.", "is_help_option": False},
                {"id": "opt_pay_sub", "label": "Recurring subscriptions or plans", "short_description": "Monthly or annual billing tiers.", "is_help_option": False},
                UNSOLD_HELP_OPTION,
            ],
            "condition": "always",
        },
        {
            "question_id": "q_gen_admin",
            "topic_key": "admin_functionality",
            "area": "Management & Admin Tools",
            "question_text": "What should you or your team be able to manage from an admin panel?",
            "why_it_matters": "Listing the exact editing and monitoring controls avoids missing back-office screens during development.",
            "options": [
                {"id": "opt_adm_content", "label": "Edit content, pages, and listings", "short_description": "Keep public information updated easily.", "is_help_option": False},
                {"id": "opt_adm_users", "label": "Manage users, requests, and status updates", "short_description": "Review submissions and track progress.", "is_help_option": False},
                {"id": "opt_adm_reports", "label": "Both management plus summary reports/exports", "short_description": "Operational control plus downloadable reports.", "is_help_option": False},
                UNSOLD_HELP_OPTION,
            ],
            "condition": "always",
        },
        {
            "question_id": "q_gen_platform",
            "topic_key": "platform_scope",
            "area": "Platform & Launch Scope",
            "question_text": "Where should the first version run?",
            "why_it_matters": "Building a responsive web app first is typically faster and easier to maintain than launching separate iOS and Android apps on day one.",
            "options": [
                {"id": "opt_web_resp", "label": "Responsive website (desktop & mobile browsers)", "short_description": "Works on phones and computers via one web build.", "is_help_option": False},
                {"id": "opt_mobile_app", "label": "Dedicated mobile app (iOS / Android)", "short_description": "App store distribution and native device features.", "is_help_option": False},
                {"id": "opt_both_plat", "label": "Both web platform and mobile app", "short_description": "Largest scope; ideal when mobile access is essential daily.", "is_help_option": False},
                UNSOLD_HELP_OPTION,
            ],
            "condition": "always",
        },
    ]


def _infer_purchase_branch(state: dict[str, Any]) -> str:
    """Return 'direct', 'enquiry', 'hybrid', or 'unknown' based on confirmed answers."""
    answers = state.get("answer_map") or {}
    pm = (answers.get("purchase_model") or "").lower()
    if not pm:
        # Also inspect raw user answers
        joined = " ".join(m.get("content", "").lower() for m in state.get("user_messages", []))
        if any(k in joined for k in ["contact the seller", "contact seller", "enquiry", "inquiry only"]):
            return "enquiry"
        if any(k in joined for k in ["directly through the website", "direct purchase", "online checkout", "add to cart", "shopping cart"]):
            return "direct"
        return "unknown"
    if "both" in pm or "hybrid" in pm:
        return "hybrid"
    if any(k in pm for k in ["contact", "seller", "enquiry", "inquiry", "message"]):
        return "enquiry"
    if any(k in pm for k in ["direct", "website", "cart", "checkout", "buy online"]):
        return "direct"
    return "unknown"


def interpret_response(
    answer_text: str,
    selected_option_id: Optional[str],
    active_question: Optional[dict[str, Any]],
    state: dict[str, Any],
) -> dict[str, Any]:
    if is_uncertainty_response(answer_text, selected_option_id):
        return {
            "needs_explanation": True,
            "explanation_depth": "detailed",
            "explanation_focus": "both",
            "specific_term": None,
            "is_vague": False,
            "vague_terms": [],
            "clarification_question_hint": None,
            "detected_contradiction": None,
            "interpreted_decision": "User requested an explanation before deciding.",
            "skip_area_keys": [],
            "unlock_area_keys": [],
        }

    vague_hits = [] if (
        selected_option_id
        and active_question
        and any(
            o.get("id") == selected_option_id and not o.get("is_help_option")
            for o in (active_question.get("options") or [])
        )
    ) else detect_vague_terms(answer_text)
    previous_answers = [m.get("content", "") for m in state.get("user_messages", [])]
    contradiction = detect_contradictions(
        answer_text, previous_answers, state.get("requirements", [])
    )

    skip_keys: list[str] = []
    unlock_keys: list[str] = []
    lower = answer_text.lower()
    topic = (active_question or {}).get("topic_key")

    if topic == "purchase_model":
        if any(k in lower for k in ["contact", "seller", "enquiry", "inquiry"]) and "both" not in lower:
            skip_keys = ["shopping_cart", "payment", "delivery", "order_management"]
            unlock_keys = ["seller_enquiry"]
        elif any(k in lower for k in ["direct", "website", "online"]) and "both" not in lower:
            skip_keys = ["seller_enquiry"]
            unlock_keys = ["shopping_cart", "payment", "delivery", "order_management"]

    if topic == "product_catalogue" and "digital" in lower:
        skip_keys.append("delivery")

    return {
        "needs_explanation": False,
        "explanation_depth": "standard",
        "explanation_focus": "options",
        "specific_term": None,
        "is_vague": len(vague_hits) > 0,
        "vague_terms": [h["term"] for h in vague_hits],
        "clarification_question_hint": vague_hits[0]["clarification"] if vague_hits else None,
        "detected_contradiction": contradiction,
        "interpreted_decision": answer_text.strip(),
        "skip_area_keys": skip_keys,
        "unlock_area_keys": unlock_keys,
    }


def analyze_requirements(
    state: dict[str, Any],
    latest_answer: Optional[str] = None,
    active_question: Optional[dict[str, Any]] = None,
    interpretation: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Build updated evidence-linked requirements strictly separating confirmed vs. suggested."""
    ptype = state.get("project_type") or _classify_project_type(state.get("initial_idea", ""))
    areas = state.get("requirement_areas") or []
    skipped = set(state.get("skipped_area_keys") or [])
    if interpretation:
        skipped.update(interpretation.get("skip_area_keys") or [])

    results: list[dict[str, Any]] = []

    # 1. Seed initial MISSING areas for topics not skipped and not yet addressed
    existing_by_key = {r["req_key"]: r for r in state.get("requirements", [])}
    for area in areas:
        key = area.get("key")
        if not key or key in skipped:
            continue
        if key not in existing_by_key:
            results.append(
                {
                    "req_key": f"area_{key}",
                    "area": area.get("name", key.replace("_", " ").title()),
                    "title": area.get("name", key.replace("_", " ").title()),
                    "description": area.get("description", ""),
                    "status": "MISSING",
                    "origin": "system_gap",
                    "source_evidence": None,
                    "clarification_needed": f"Still needs input on {area.get('name', key).lower()}.",
                    "vague_terms": [],
                    "contradiction_note": None,
                    "priority": area.get("priority", "medium"),
                }
            )

    # 2. Check initial idea for vague terms (only during initial pass)
    if not latest_answer:
        idea = state.get("initial_idea", "")
        vague_in_idea = detect_vague_terms(idea)
        if vague_in_idea:
            results.append(
                {
                    "req_key": "initial_vague_detail",
                    "area": "General Scope",
                    "title": f"Clarify expected meaning of \"{vague_in_idea[0]['term']}\"",
                    "description": f"Your initial idea mentions \"{vague_in_idea[0]['term']}\", which needs a measurable target.",
                    "status": "UNCLEAR",
                    "origin": "user",
                    "source_evidence": idea.strip()[:240],
                    "clarification_needed": vague_in_idea[0]["clarification"],
                    "vague_terms": [h["term"] for h in vague_in_idea],
                    "contradiction_note": None,
                    "priority": "high",
                }
            )
        # Seed a single clearly-marked AI suggestion as PENDING_CONFIRMATION (never CONFIRMED!)
        if ptype == "ecommerce":
            results.append(
                {
                    "req_key": "suggest_order_tracking",
                    "area": "Order Management & Returns",
                    "title": "Customer Order Tracking Page",
                    "description": "Suggested option: allow customers to view order status updates (Confirmed, Packed, Shipped, Delivered) using an order number or account.",
                    "status": "PENDING_CONFIRMATION",
                    "origin": "ai_suggestion",
                    "source_evidence": None,
                    "clarification_needed": "Confirm if you want this feature included or remove it.",
                    "vague_terms": [],
                    "contradiction_note": None,
                    "priority": "low",
                }
            )
        elif ptype == "booking":
            results.append(
                {
                    "req_key": "suggest_calendar_sync",
                    "area": "Admin & Calendar Management",
                    "title": "Two-Way Google Calendar Sync",
                    "description": "Suggested option: automatically block booked times inside staff Google Calendars.",
                    "status": "PENDING_CONFIRMATION",
                    "origin": "ai_suggestion",
                    "source_evidence": None,
                    "clarification_needed": "Confirm if you want this capability included.",
                    "vague_terms": [],
                    "contradiction_note": None,
                    "priority": "low",
                }
            )
        else:
            results.append(
                {
                    "req_key": "suggest_email_notifications",
                    "area": "Communication & Updates",
                    "title": "Automated Email Notifications",
                    "description": "Suggested option: send automatic email alerts when key submissions or status changes occur.",
                    "status": "PENDING_CONFIRMATION",
                    "origin": "ai_suggestion",
                    "source_evidence": None,
                    "clarification_needed": "Confirm if you want this capability included.",
                    "vague_terms": [],
                    "contradiction_note": None,
                    "priority": "low",
                }
            )
        return results

    # 3. Process the latest user answer with verbatim evidence link
    interp = interpretation or {}
    if interp.get("needs_explanation"):
        return []

    topic_key = (active_question or {}).get("topic_key") or "general_input"
    area_name = (active_question or {}).get("area") or "General"
    evidence = latest_answer.strip()
    is_vague = bool(interp.get("is_vague"))
    vague_terms = interp.get("vague_terms") or []
    contradiction = interp.get("detected_contradiction")
    follow_up_key = (active_question or {}).get("follow_up_for_req_key")

    # If answering a vague-term clarification follow-up, resolve that item when concrete
    if follow_up_key and follow_up_key in existing_by_key:
        if not is_vague and not contradiction:
            prior = existing_by_key[follow_up_key]
            results.append(
                {
                    "req_key": follow_up_key,
                    "area": prior.get("area", area_name),
                    "title": prior.get("title", "Clarified Requirement"),
                    "description": f"Clarified detail: {evidence}",
                    "status": "CONFIRMED",
                    "origin": "user",
                    "source_evidence": evidence,
                    "clarification_needed": None,
                    "vague_terms": [],
                    "contradiction_note": None,
                    "priority": prior.get("priority", "high"),
                }
            )
            return results

    req_key = f"area_{topic_key}" if f"area_{topic_key}" in existing_by_key else topic_key
    lower_ans = evidence.lower()

    # Check if user explicitly wants to remove a suggestion
    if (active_question or {}).get("suggested_by_ai"):
        if any(k in lower_ans for k in ["no", "skip", "not needed", "later", "reject"]):
            results.append(
                {
                    "req_key": follow_up_key or req_key,
                    "area": area_name,
                    "title": (active_question or {}).get("area", "Suggested Feature"),
                    "description": f"User declined this suggestion: {evidence}",
                    "status": "REJECTED",
                    "origin": "ai_suggestion",
                    "source_evidence": evidence,
                    "clarification_needed": None,
                    "vague_terms": [],
                    "contradiction_note": None,
                    "priority": "low",
                }
            )
            return results

    title_map = {
        "purchase_model": "Purchase Flow Model",
        "product_catalogue": "Product Catalogue Structure",
        "payment": "Accepted Payment Methods",
        "delivery": "Delivery & Fulfillment Rules",
        "customer_accounts": "Customer Account Policy",
        "order_management": "Cancellation & Return Handling",
        "seller_enquiry": "Seller Enquiry Channel",
        "enquiry_communication": "Enquiry Details & Reply Target",
        "admin_functionality": "Admin & Management Controls",
        "booking_flow": "Booking Confirmation Model",
        "notifications": "Confirmations & Reminders",
        "core_workflow": "Primary User Workflow",
        "user_roles": "User Accounts & Roles",
        "monetization": "Payments / Monetization Scope",
        "platform_scope": "Target Launch Platforms",
    }

    status = "UNCLEAR" if (is_vague or contradiction) else "CONFIRMED"
    clarification = None
    if contradiction:
        clarification = contradiction
    elif is_vague:
        clarification = interp.get("clarification_question_hint") or (
            f"Please replace \"{', '.join(vague_terms)}\" with a concrete target or expectation."
        )

    results.append(
        {
            "req_key": req_key,
            "area": area_name,
            "title": title_map.get(topic_key, f"{area_name} Requirement"),
            "description": f"User specified: {evidence}",
            "status": status,
            "origin": "user",
            "source_evidence": evidence,
            "clarification_needed": clarification,
            "vague_terms": vague_terms,
            "contradiction_note": contradiction,
            "priority": "high" if (is_vague or contradiction) else "medium",
        }
    )

    # Also detect specific mentions inside free text (e.g., user says "I want fast delivery" while answering another question!)
    if "delivery" in lower_ans and topic_key != "delivery":
        d_vague = detect_vague_terms(evidence)
        if d_vague:
            results.append(
                {
                    "req_key": "area_delivery",
                    "area": "Delivery & Fulfillment",
                    "title": "Delivery Speed Expectation",
                    "description": f"Mentioned delivery expectation: \"{evidence}\" — needs a measurable timeframe.",
                    "status": "UNCLEAR",
                    "origin": "user",
                    "source_evidence": evidence,
                    "clarification_needed": d_vague[0]["clarification"],
                    "vague_terms": [v["term"] for v in d_vague],
                    "contradiction_note": None,
                    "priority": "high",
                }
            )

    # If user picked direct purchase in e-commerce, keep order tracking as PENDING_CONFIRMATION suggestion
    if ptype == "ecommerce" and topic_key == "purchase_model" and "direct" in lower_ans:
        if "suggest_order_tracking" not in existing_by_key:
            results.append(
                {
                    "req_key": "suggest_order_tracking",
                    "area": "Order Management & Returns",
                    "title": "Customer Order Tracking Page",
                    "description": "Suggested option: allow customers to track shipment status after checkout.",
                    "status": "PENDING_CONFIRMATION",
                    "origin": "ai_suggestion",
                    "source_evidence": None,
                    "clarification_needed": "Confirm if you want this included in version 1.",
                    "vague_terms": [],
                    "contradiction_note": None,
                    "priority": "low",
                }
            )
    return results


def generate_next_question(state: dict[str, Any]) -> dict[str, Any]:
    ptype = state.get("project_type") or _classify_project_type(state.get("initial_idea", ""))
    asked_topics = set(state.get("asked_topic_keys") or [])
    skipped_areas = set(state.get("skipped_area_keys") or [])
    requirements = state.get("requirements") or []

    # Priority 1: Contradictions first!
    for req in requirements:
        if req.get("contradiction_note") and req.get("status") == "UNCLEAR":
            q_id = f"q_contradict_{req['req_key']}"
            if q_id not in (state.get("asked_question_ids") or []):
                return {
                    "is_complete": False,
                    "completion_reason": None,
                    "question": {
                        "question_id": q_id,
                        "topic_key": req["req_key"].replace("area_", ""),
                        "area": req.get("area", "Scope Check"),
                        "question_text": f"I noticed a possible conflict: {req['contradiction_note']} Which option should we follow?",
                        "why_it_matters": "Resolving conflicting choices ensures the brief has one consistent build plan without hidden scope surprises.",
                        "input_type": "single_choice_or_text",
                        "options": [
                            {"id": "opt_keep_new", "label": "Use my latest choice", "short_description": "Update the plan to match my most recent answer.", "is_help_option": False},
                            {"id": "opt_keep_old", "label": "Keep my earlier choice", "short_description": "Ignore the conflicting detail and follow my earlier direction.", "is_help_option": False},
                            UNSOLD_HELP_OPTION,
                        ],
                        "follow_up_for_req_key": req["req_key"],
                        "suggested_by_ai": False,
                        "allow_free_text": True,
                        "is_clarification": True,
                        "related_evidence": req.get("source_evidence"),
                    },
                }

    # Priority 2: Vague / UNCLEAR requirements needing measurable detail
    for req in requirements:
        if req.get("status") == "UNCLEAR" and not req.get("contradiction_note"):
            q_id = f"q_clarify_{req['req_key']}"
            if q_id not in (state.get("asked_question_ids") or []):
                vague_list = req.get("vague_terms") or []
                term_label = f'"{vague_list[0]}"' if vague_list else "that requirement"
                clarify_prompt = req.get("clarification_needed") or f"Could you share a concrete, measurable target for {term_label}?"
                is_delivery = "delivery" in (req.get("area", "") + req.get("title", "") + (req.get("source_evidence") or "")).lower()
                options = (
                    [
                        {"id": "opt_same_day", "label": "Same-day (within 4–8 hours)", "short_description": "Requires local dispatch or courier partners.", "is_help_option": False},
                        {"id": "opt_next_day", "label": "Next-day / 24–48 hours", "short_description": "Standard express shipping expectation.", "is_help_option": False},
                        {"id": "opt_standard_3_5", "label": "3–5 business days", "short_description": "Regular nationwide courier delivery.", "is_help_option": False},
                        UNSOLD_HELP_OPTION,
                    ]
                    if is_delivery
                    else [
                        UNSOLD_HELP_OPTION,
                    ]
                )
                return {
                    "is_complete": False,
                    "completion_reason": None,
                    "question": {
                        "question_id": q_id,
                        "topic_key": f"clarify_{req['req_key']}",
                        "area": req.get("area", "Clarification"),
                        "question_text": f"You mentioned \"{req.get('source_evidence') or req.get('title')}\". To make {term_label} measurable: {clarify_prompt}",
                        "why_it_matters": "Replacing vague phrases with concrete targets prevents misunderstandings about cost, effort, and acceptance criteria.",
                        "input_type": "single_choice_or_text" if len(options) > 1 else "text",
                        "options": options,
                        "follow_up_for_req_key": req["req_key"],
                        "suggested_by_ai": False,
                        "allow_free_text": True,
                        "is_clarification": True,
                        "related_evidence": req.get("source_evidence"),
                    },
                }

    # Priority 3: Dynamic branching catalog questions
    catalog = _build_question_catalog(ptype)
    branch = _infer_purchase_branch(state)
    asked_ids = set(state.get("asked_question_ids") or [])

    for item in catalog:
        cond = item.get("condition", "always")
        if cond == "direct_purchase" and branch not in ("direct", "hybrid"):
            continue
        if cond == "seller_enquiry" and branch not in ("enquiry", "hybrid"):
            continue
        topic = item["topic_key"]
        if topic in skipped_areas:
            continue
        if item["question_id"] in asked_ids or topic in asked_topics:
            continue
        clean = {k: v for k, v in item.items() if k != "condition"}
        clean.setdefault("input_type", "single_choice_or_text")
        clean.setdefault("follow_up_for_req_key", None)
        clean.setdefault("suggested_by_ai", False)
        clean.setdefault("allow_free_text", True)
        clean.setdefault("is_clarification", False)
        clean.setdefault("related_evidence", None)
        return {
            "is_complete": False,
            "completion_reason": None,
            "question": clean,
        }

    # Priority 4: Ask user to confirm or skip one pending AI suggestion if core questions are done
    for req in requirements:
        if req.get("status") == "PENDING_CONFIRMATION" and req.get("origin") == "ai_suggestion":
            q_id = f"q_suggest_{req['req_key']}"
            if q_id not in asked_ids:
                return {
                    "is_complete": False,
                    "completion_reason": None,
                    "question": {
                        "question_id": q_id,
                        "topic_key": f"confirm_{req['req_key']}",
                        "area": req.get("area", "Optional Enhancement"),
                        "question_text": f"Would you like to include this optional suggestion: {req['title']}?",
                        "why_it_matters": f"{req.get('description', '')} Confirming keeps it in scope; skipping keeps version 1 leaner.",
                        "input_type": "single_choice_or_text",
                        "options": [
                            {"id": "opt_confirm_yes", "label": "Yes, include it", "short_description": "Move this suggestion into Confirmed Requirements.", "is_help_option": False},
                            {"id": "opt_confirm_no", "label": "No, skip for now", "short_description": "Keep this out of the first release.", "is_help_option": False},
                            UNSOLD_HELP_OPTION,
                        ],
                        "follow_up_for_req_key": req["req_key"],
                        "suggested_by_ai": True,
                        "allow_free_text": True,
                        "is_clarification": False,
                        "related_evidence": None,
                    },
                }

    return {
        "is_complete": True,
        "completion_reason": "All core requirement areas relevant to your project path have been explored. Review your brief, approve or reject any pending suggestions, and finalize when ready.",
        "question": None,
    }


def explain_options(
    question: dict[str, Any],
    depth: str = "standard",
    focus: str = "both",
    specific_term: Optional[str] = None,
) -> dict[str, Any]:
    topic = question.get("topic_key", "")
    options = [o for o in (question.get("options") or []) if not o.get("is_help_option")]

    curated: dict[str, dict[str, Any]] = {
        "purchase_model": {
            "summary": "This decides whether customers complete a full checkout on your website or simply contact you to finalize the sale.",
            "option_explanations": [
                {"label": "Directly through the website", "explanation": "Shoppers add items to a cart, enter shipping details, and submit an order immediately inside your website."},
                {"label": "By contacting the seller", "explanation": "Shoppers browse items as a digital catalogue and reach out via a form, phone, or chat to confirm price, stock, or customization."},
                {"label": "Both depending on the product", "explanation": "Standard ready-made items sell through checkout, while bespoke or bulk products use an enquiry form."},
            ],
            "why_it_matters": "Direct purchasing needs a shopping cart, checkout flow, payment handling, and order records. Seller enquiry skips checkout complexity and focuses on generating clear leads.",
            "real_world_examples": [
                "A clothing boutique uses direct checkout because prices and sizes are fixed.",
                "A custom furniture maker uses seller enquiry because dimensions and shipping quotes vary per buyer.",
            ],
        },
        "payment": {
            "summary": "Here are the common ways customers can pay when placing an order online.",
            "option_explanations": [
                {"label": "Online payment", "explanation": "Customers pay digitally through the website using cards, UPI, wallets, or bank transfer at checkout."},
                {"label": "Cash on delivery", "explanation": "Customers place the order online and pay in cash (or card on doorstep) when the product is delivered."},
                {"label": "Both online and cash on delivery", "explanation": "Customers can select whichever payment method they trust most during checkout."},
            ],
            "why_it_matters": "Online payment requires connecting a payment gateway and confirming successful transactions automatically. Cash on delivery requires order confirmation and delivery handling.",
            "real_world_examples": [
                "Digital downloads usually require online payment only since there is no physical delivery.",
                "Local retail stores often offer both to build trust with first-time buyers.",
            ],
        },
        "delivery": {
            "summary": "Setting a clear delivery approach tells shoppers when to expect their items and defines how orders are fulfilled.",
            "option_explanations": [
                {"label": "Standard shipping (e.g., 3–7 business days)", "explanation": "You hand packages to a courier service and share tracking numbers with buyers."},
                {"label": "Local delivery within 24–48 hours", "explanation": "Deliveries stay within a nearby city or postal code range using your own staff or local couriers."},
                {"label": "Store pickup only", "explanation": "Buyers reserve and pay online, then collect their order from your physical address."},
            ],
            "why_it_matters": "Delivery distance and promised speed determine shipping fee rules, address checks at checkout, and whether you need courier tracking.",
            "real_world_examples": [
                "A bakery focuses on same-day local delivery or store pickup.",
                "A handmade accessories shop ships nationwide in 3–5 business days.",
            ],
        },
        "customer_accounts": {
            "summary": "This controls whether shoppers must sign up before buying or can finish quickly as guests.",
            "option_explanations": [
                {"label": "Allow guest checkout + optional accounts", "explanation": "New visitors can buy immediately with just email/address, while returning customers can create an account to save details."},
                {"label": "Require customer accounts", "explanation": "Every customer creates a password and profile before ordering, keeping all order history linked to logins."},
                {"label": "Guest checkout only", "explanation": "No login pages or passwords at all; updates go directly by email or phone."},
            ],
            "why_it_matters": "Mandatory accounts make repeat tracking easier but can reduce completed checkouts for first-time buyers.",
            "real_world_examples": [
                "Subscription boxes require accounts so customers can manage recurring renewals.",
                "Gift shops frequently enable guest checkout to keep purchases effortless.",
            ],
        },
        "admin_functionality": {
            "summary": "This decides how day-to-day updates like adding products, changing prices, or reviewing requests will happen.",
            "option_explanations": [
                {"label": "Yes, a private admin dashboard", "explanation": "You sign in to a protected management screen to update content, stock, prices, and order statuses yourself."},
                {"label": "Just a simple product list updater", "explanation": "A lightweight screen only for managing listings while orders are tracked separately."},
                {"label": "Developer will update it for now", "explanation": "No admin screens are built yet; changes are made directly in code or data files by a developer."},
            ],
            "why_it_matters": "A dedicated admin panel takes extra build time up front, but saves ongoing effort if your catalogue or status updates change weekly.",
            "real_world_examples": [
                "A store adding seasonal items every week benefits immediately from an admin dashboard.",
                "A studio updating 5 portfolio items twice a year may not need a full admin panel on day one.",
            ],
        },
    }

    if topic in curated:
        data = curated[topic]
        examples = data["real_world_examples"] if depth != "brief" else []
        if depth == "brief":
            opt_expl = [
                {"label": o["label"], "explanation": o["explanation"].split(".")[0] + "."}
                for o in data["option_explanations"]
            ]
        else:
            opt_expl = data["option_explanations"]
        return {
            "question_id": question.get("question_id", ""),
            "topic_key": topic,
            "summary": data["summary"],
            "option_explanations": opt_expl,
            "why_it_matters": data["why_it_matters"],
            "real_world_examples": examples,
            "depth": depth,
            "returns_to_question": question,
        }

    # Generic contextual breakdown built directly from the question's own options
    opt_explanations = [
        {
            "label": o.get("label", "Option"),
            "explanation": o.get("short_description")
            or f"Choosing \"{o.get('label', 'this option')}\" guides the brief toward that workflow and shapes related follow-up questions.",
        }
        for o in options
    ]
    examples = (
        [
            "If you want the fastest first launch, start with the option that handles your core task with the fewest moving parts.",
            "If multiple teams or customers rely on self-service from day one, choose the option that avoids manual follow-up.",
        ]
        if depth == "detailed"
        else []
    )
    summary = (
        f"About \"{specific_term}\": " if specific_term else ""
    ) + "Here is what each choice means in plain language so you can pick comfortably."

    return {
        "question_id": question.get("question_id", ""),
        "topic_key": topic,
        "summary": summary,
        "option_explanations": opt_explanations,
        "why_it_matters": question.get("why_it_matters")
        or "This choice shapes what needs to be built, how long development takes, and how users interact with the product.",
        "real_world_examples": examples,
        "depth": depth,
        "returns_to_question": question,
    }
