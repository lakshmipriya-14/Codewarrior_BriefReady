"""Automated verification suite covering BriefReady Scenarios A through G."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure isolated SQLite test DB before importing the FastAPI app
os.environ["DATABASE_URL"] = "sqlite:///./test_briefready.db"
os.environ["GEMINI_API_KEY"] = ""  # Deterministic test run without live external quota dependency

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def test_health_endpoint(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["ai_mode"] in ("gemini", "fallback")


def test_scenario_a_ecommerce_understanding_and_first_question(client: TestClient):
    """Scenario A: 'I need an e-commerce website.' identifies project & starts adaptive discovery."""
    res = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."})
    assert res.status_code == 201
    data = res.json()
    assert data["project"]["category"] == "E-Commerce"
    area_keys = [a["key"] for a in data["project"]["requirement_areas"]]
    assert "purchase_model" in area_keys
    assert "product_catalogue" in area_keys
    assert data["current_question"] is not None
    assert data["current_question"]["topic_key"] == "purchase_model"
    # Discovery areas must NOT be automatically confirmed!
    confirmed = [r for r in data["requirements_summary"]["items"] if r["status"] == "CONFIRMED"]
    assert len(confirmed) == 0


def test_scenario_b_direct_purchase_path(client: TestClient):
    """Scenario B: Choosing direct purchasing asks about catalogue, payment, delivery, and accounts."""
    start = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid = start["project"]["id"]

    turn1 = client.post(
        f"/api/projects/{pid}/answer",
        json={
            "answer_text": "Directly through the website",
            "selected_option_id": "opt_direct",
            "selected_option_label": "Directly through the website",
        },
    ).json()

    asked_topics = [turn1["current_question"]["topic_key"]]
    current = turn1
    # Step through a few questions in the direct purchase branch
    for _ in range(4):
        if not current["current_question"]:
            break
        q = current["current_question"]
        opt = [o for o in q["options"] if not o.get("is_help_option")][0]
        current = client.post(
            f"/api/projects/{pid}/answer",
            json={
                "answer_text": opt["label"],
                "selected_option_id": opt["id"],
                "selected_option_label": opt["label"],
            },
        ).json()
        if current["current_question"]:
            asked_topics.append(current["current_question"]["topic_key"])

    assert "payment" in asked_topics
    assert "delivery" in asked_topics
    assert "seller_enquiry" not in asked_topics


def test_scenario_c_seller_enquiry_skips_checkout(client: TestClient):
    """Scenario C: Choosing seller enquiry skips irrelevant checkout/payment/delivery questions."""
    start = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid = start["project"]["id"]

    current = client.post(
        f"/api/projects/{pid}/answer",
        json={
            "answer_text": "By contacting the seller",
            "selected_option_id": "opt_enquiry",
            "selected_option_label": "By contacting the seller",
        },
    ).json()

    seen_topics = []
    for _ in range(6):
        if not current["current_question"]:
            break
        q = current["current_question"]
        seen_topics.append(q["topic_key"])
        opt = [o for o in q["options"] if not o.get("is_help_option")][0]
        current = client.post(
            f"/api/projects/{pid}/answer",
            json={"answer_text": opt["label"], "selected_option_id": opt["id"]},
        ).json()

    assert "seller_enquiry" in seen_topics
    assert "payment" not in seen_topics
    assert "delivery" not in seen_topics
    assert "shopping_cart" not in seen_topics


def test_scenario_d_not_sure_explains_and_returns(client: TestClient):
    """Scenario D: Selecting 'Not sure. Explain.' gives an explanation and returns to the same question."""
    start = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid = start["project"]["id"]
    original_qid = start["current_question"]["question_id"]

    resp = client.post(
        f"/api/projects/{pid}/answer",
        json={
            "answer_text": "Not sure. Explain the options.",
            "selected_option_id": "opt_unsure",
            "selected_option_label": "Not sure. Explain the options.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["explanation"] is not None
    assert len(data["explanation"]["option_explanations"]) >= 2
    assert data["explanation"]["why_it_matters"]
    # Must return to the exact same unanswered question!
    assert data["current_question"]["question_id"] == original_qid

    # Direct explain endpoint with detailed depth also preserves active question
    exp_resp = client.post(
        f"/api/projects/{pid}/explain",
        json={"question_id": original_qid, "depth": "detailed", "focus": "both"},
    )
    assert exp_resp.status_code == 200
    exp_data = exp_resp.json()
    assert exp_data["current_question"]["question_id"] == original_qid
    assert len(exp_data["explanation"]["real_world_examples"]) >= 1


def test_scenario_e_vague_term_fast_delivery_flagged(client: TestClient):
    """Scenario E: 'I want fast delivery.' is marked UNCLEAR and triggers a measurable follow-up."""
    start = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid = start["project"]["id"]

    turn = client.post(
        f"/api/projects/{pid}/answer",
        json={"answer_text": "Directly through the website and I want fast delivery."},
    ).json()

    reqs = client.get(f"/api/projects/{pid}/requirements").json()
    unclear = reqs["unclear"]
    assert len(unclear) >= 1
    assert any("fast" in (r.get("vague_terms") or []) for r in unclear)
    assert turn["current_question"]["is_clarification"] is True
    assert any(a["type"] == "vague_term" for a in turn["alerts"])

    # Answering with a concrete measurable timeframe resolves the unclear requirement
    resolved_turn = client.post(
        f"/api/projects/{pid}/answer",
        json={"answer_text": "Next-day delivery within 24 hours"},
    ).json()
    reqs_after = client.get(f"/api/projects/{pid}/requirements").json()
    assert len(reqs_after["confirmed"]) >= 1
    assert resolved_turn["current_question"] is not None


def test_scenario_f_ai_suggestion_stays_pending_until_confirmed(client: TestClient):
    """Scenario F: Order tracking suggestion remains PENDING_CONFIRMATION until explicitly approved."""
    start = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid = start["project"]["id"]

    reqs = client.get(f"/api/projects/{pid}/requirements").json()
    pending = reqs["pending_confirmation"]
    assert any("tracking" in r["title"].lower() for r in pending)
    tracking_req = next(r for r in pending if "tracking" in r["title"].lower())
    assert tracking_req["origin"] == "ai_suggestion"
    assert tracking_req["source_evidence"] is None

    # Confirm explicitly via PATCH
    patch_res = client.patch(
        f"/api/requirements/{tracking_req['id']}",
        json={"status": "CONFIRMED"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "CONFIRMED"

    reqs_after = client.get(f"/api/projects/{pid}/requirements").json()
    assert any(r["id"] == tracking_req["id"] for r in reqs_after["confirmed"])
    assert not any(r["id"] == tracking_req["id"] for r in reqs_after["pending_confirmation"])


def test_scenario_g_complete_brief_edit_finalize_and_pdf_export(client: TestClient):
    """Scenario G: Completing discovery generates an editable structured brief with PDF export."""
    start = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid = start["project"]["id"]

    current = start
    # Complete the whole flow cleanly
    for _ in range(14):
        if current.get("is_complete") or not current.get("current_question"):
            break
        q = current["current_question"]
        opts = [o for o in q.get("options", []) if not o.get("is_help_option")]
        text = opts[0]["label"] if opts else "Standard measurable target of 48 hours"
        current = client.post(
            f"/api/projects/{pid}/answer",
            json={"answer_text": text, "selected_option_id": opts[0]["id"] if opts else None},
        ).json()

    brief_res = client.get(f"/api/projects/{pid}/brief")
    assert brief_res.status_code == 200
    brief_json = brief_res.json()["content_json"]
    for key in [
        "project_title",
        "project_overview",
        "project_objectives",
        "target_users",
        "confirmed_requirements",
        "features_and_modules",
        "pages_and_screens",
        "user_roles",
        "technical_requirements",
        "deliverables_checklist",
        "client_responsibilities",
        "developer_responsibilities",
        "acceptance_criteria",
        "unresolved_decisions",
        "missing_information",
        "pending_confirmation_suggestions",
    ]:
        assert key in brief_json

    # Edit brief title
    edited = dict(brief_json)
    edited["project_title"] = "Custom Retail Web Store"
    put_res = client.put(
        f"/api/projects/{pid}/brief",
        json={"content_json": edited, "edited_fields": ["project_title"]},
    )
    assert put_res.status_code == 200
    assert put_res.json()["content_json"]["project_title"] == "Custom Retail Web Store"

    # Finalize brief
    fin_res = client.post(
        f"/api/projects/{pid}/brief/finalize",
        json={"acknowledge_open_items": True, "final_notes": "Approved for development kick-off."},
    )
    assert fin_res.status_code == 200
    assert fin_res.json()["is_finalized"] is True

    # Export PDF
    pdf_res = client.get(f"/api/projects/{pid}/brief/export/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    """Lightweight PDF text extractor handling ReportLab ASCII85 + FlateDecode streams."""
    import base64
    import re
    import zlib

    chunks = []
    for match in re.finditer(rb"stream\r?\n(.*?)\s*endstream", pdf_bytes, re.DOTALL):
        data = match.group(1).strip()
        if data.endswith(b"~>"):
            try:
                body = data[2:-2] if data.startswith(b"<~") else data[:-2]
                data = base64.a85decode(body, adobe=False)
            except Exception:
                pass
        try:
            data = zlib.decompress(data)
        except Exception:
            pass
        text = data.decode("latin-1", errors="ignore")
        for s in re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", text):
            chunks.append(s.replace(r"\(", "(").replace(r"\)", ")"))
    return " ".join(chunks)


def test_tech_stack_static_portfolio_is_lightweight_no_ai_no_db(client: TestClient):
    """Static portfolio gets lightweight frontend + static hosting — no DB, no Backend, no AI/ML."""
    start = client.post(
        "/api/projects",
        json={"initial_idea": "I need a simple static portfolio website to showcase my photography and receive contact enquiries."},
    ).json()
    pid = start["project"]["id"]

    stack = client.get(f"/api/projects/{pid}/tech-stack").json()
    recs = stack["recommendations"]
    cats = [r["category"] for r in recs]

    assert "Frontend" in cats
    assert "Hosting and Deployment" in cats
    assert "Database" not in cats
    assert "Backend" not in cats
    assert "AI/ML" not in cats
    assert "Authentication and Security" not in cats
    # Must never auto-confirm AI recommendations
    assert all(r["status"] == "PENDING_CONFIRMATION" for r in recs)


def test_tech_stack_ecommerce_direct_vs_enquiry_and_no_unrequested_ai(client: TestClient):
    """Direct checkout e-commerce includes backend/DB/payments; enquiry-only skips payment gateway; neither adds AI/ML."""
    # Direct checkout with online payments
    s1 = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid1 = s1["project"]["id"]
    client.post(f"/api/projects/{pid1}/answer", json={"answer_text": "Directly through the website", "selected_option_id": "opt_direct"})
    client.post(f"/api/projects/{pid1}/answer", json={"answer_text": "Items with sizes, colors, or options", "selected_option_id": "opt_variants"})
    client.post(f"/api/projects/{pid1}/answer", json={"answer_text": "Online payment", "selected_option_id": "opt_online"})

    stack1 = client.get(f"/api/projects/{pid1}/tech-stack").json()
    cats1 = [r["category"] for r in stack1["recommendations"]]
    assert "Frontend" in cats1
    assert "Backend" in cats1
    assert "Database" in cats1
    assert "APIs and Integrations" in cats1  # Payment gateway
    assert "AI/ML" not in cats1
    assert all(r["status"] == "PENDING_CONFIRMATION" for r in stack1["recommendations"])

    # Enquiry-only e-commerce skips payment gateway
    s2 = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid2 = s2["project"]["id"]
    client.post(f"/api/projects/{pid2}/answer", json={"answer_text": "By contacting the seller", "selected_option_id": "opt_enquiry"})
    stack2 = client.get(f"/api/projects/{pid2}/tech-stack").json()
    names2 = " ".join(r["technology_name"].lower() for r in stack2["recommendations"])
    assert "razorpay" not in names2 and "stripe" not in names2


def test_tech_stack_realtime_collaboration_and_user_decisions(client: TestClient):
    """Real-time collaboration gets WebSocket/Socket.IO stack, and users can accept/modify/reject items."""
    start = client.post(
        "/api/projects",
        json={"initial_idea": "I want a real-time team collaboration app with shared boards and live chat."},
    ).json()
    pid = start["project"]["id"]

    stack = client.get(f"/api/projects/{pid}/tech-stack").json()
    joined = " ".join(r["technology_name"].lower() + " " + r["purpose"].lower() for r in stack["recommendations"])
    assert "socket" in joined or "websocket" in joined
    assert "AI/ML" not in [r["category"] for r in stack["recommendations"]]

    first_id = stack["recommendations"][0]["id"]
    second_id = stack["recommendations"][1]["id"]

    # Accept first recommendation
    acc = client.patch(f"/api/projects/{pid}/tech-stack/{first_id}", json={"status": "CONFIRMED"}).json()
    assert next(r for r in acc["recommendations"] if r["id"] == first_id)["status"] == "CONFIRMED"

    # Modify second recommendation
    mod = client.patch(
        f"/api/projects/{pid}/tech-stack/{second_id}",
        json={"technology_name": "FastAPI WebSockets", "user_note": "Team prefers Python"},
    ).json()
    mod_item = next(r for r in mod["recommendations"] if r["id"] == second_id)
    assert mod_item["status"] == "MODIFIED"
    assert mod_item["technology_name"] == "FastAPI WebSockets"

    # Reject third recommendation and ensure it stays excluded from PDF
    third = stack["recommendations"][2]
    rej = client.patch(f"/api/projects/{pid}/tech-stack/{third['id']}", json={"status": "REJECTED"}).json()
    assert next(r for r in rej["recommendations"] if r["id"] == third["id"])["status"] == "REJECTED"

    pdf_bytes = client.get(f"/api/projects/{pid}/brief/export/pdf").content
    pdf_text = _extract_pdf_text(pdf_bytes)
    assert third["technology_name"] not in pdf_text
    assert "FastAPI WebSockets" in pdf_text


def test_tech_stack_includes_ai_only_when_user_project_needs_ai(client: TestClient):
    """AI/ML category appears ONLY when the user's proposed product itself needs AI/ML."""
    start = client.post(
        "/api/projects",
        json={"initial_idea": "I want a SaaS dashboard with an AI chatbot and recommendation engine for sales teams."},
    ).json()
    pid = start["project"]["id"]
    stack = client.get(f"/api/projects/{pid}/tech-stack").json()
    cats = [r["category"] for r in stack["recommendations"]]
    assert "AI/ML" in cats


def test_pdf_conditional_omission_of_empty_sections_and_page_numbers(client: TestClient):
    """PDF omits empty sections and filler messages, keeps unresolved decisions when present, and includes page numbers."""
    start = client.post("/api/projects", json={"initial_idea": "I need a simple static portfolio website."}).json()
    pid = start["project"]["id"]

    # Initially there are MISSING/PENDING items, so Pending Decisions SHOULD appear
    pdf_with_pending = _extract_pdf_text(client.get(f"/api/projects/{pid}/brief/export/pdf").content)
    assert "Pending Decisions" in pdf_with_pending
    assert "Page 1 of" in pdf_with_pending

    # Confirm/resolve ALL open requirements & suggestions so zero pending decisions remain
    reqs = client.get(f"/api/projects/{pid}/requirements").json()
    for bucket in ("unclear", "missing", "pending_confirmation"):
        for r in reqs[bucket]:
            client.patch(f"/api/requirements/{r['id']}", json={"status": "CONFIRMED"})

    pdf_clean = _extract_pdf_text(client.get(f"/api/projects/{pid}/brief/export/pdf").content)
    assert "Pending Decisions" not in pdf_clean
    for forbidden_filler in [
        "No ambiguous questions found",
        "No missing requirements",
        "No errors detected",
        "No pending confirmations",
        "No unresolved issues",
    ]:
        assert forbidden_filler.lower() not in pdf_clean.lower()
    assert "Page 1 of" in pdf_clean


def test_sse_stream_start_emits_authentic_stages_and_complete(client: TestClient):
    """POST /api/projects/stream yields staged SSE events and ends with full bootstrap payload."""
    import json

    resp = client.post(
        "/api/projects/stream",
        json={"initial_idea": "I need an e-commerce website."},
    )
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers.get("content-type", "")

    events = []
    for block in resp.text.strip().split("\n\n"):
        lines = block.strip().splitlines()
        event_name = None
        data_line = None
        for line in lines:
            if line.startswith("event:"):
                event_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_line = line.split(":", 1)[1].strip()
        if event_name and data_line:
            events.append((event_name, json.loads(data_line)))

    stage_keys = [d.get("stage") for name, d in events if name == "stage" and d.get("status") == "done"]
    assert "understanding" in stage_keys
    assert "areas" in stage_keys
    assert "questions" in stage_keys
    assert "session" in stage_keys

    complete_events = [d for name, d in events if name == "complete"]
    assert len(complete_events) == 1
    payload = complete_events[0]["data"]
    assert payload["project"]["category"] == "E-Commerce"
    assert payload["current_question"] is not None
    assert payload["current_question"]["topic_key"] == "purchase_model"


def test_assistant_bot_clarifies_swaps_tech_updates_prompt_and_accepts(client: TestClient):
    """POST /api/projects/{id}/assistant handles doubts, tech swaps, prompt edits, and stack approval."""
    start = client.post("/api/projects", json={"initial_idea": "I need an e-commerce website."}).json()
    pid = start["project"]["id"]

    # 1. Doubt clarification (no unintended confirmations)
    clarify = client.post(
        f"/api/projects/{pid}/assistant",
        json={"message": "Explain the recommended tech stack", "context_mode": "tech_stack"},
    )
    assert clarify.status_code == 200
    c_body = clarify.json()
    assert c_body["action_type"] == "clarify"
    assert all(r["status"] == "PENDING_CONFIRMATION" for r in c_body["tech_stack"]["recommendations"])

    # 2. Swap database via chat
    swap = client.post(
        f"/api/projects/{pid}/assistant",
        json={"message": "Switch database to MySQL", "context_mode": "tech_stack"},
    ).json()
    db_rec = next(r for r in swap["tech_stack"]["recommendations"] if r["category"] == "Database")
    assert db_rec["technology_name"] == "MySQL"
    assert db_rec["status"] == "MODIFIED"

    # 3. Update project prompt via assistant
    upd = client.post(
        f"/api/projects/{pid}/assistant",
        json={
            "message": "Change my project prompt to an e-commerce website for organic spices with Hindi language support",
            "context_mode": "prompt",
        },
    ).json()
    assert upd["action_type"] == "update_idea"
    assert "organic spices" in upd["project"]["initial_idea"].lower()

    # 4. Accept recommended tech stack
    acc = client.post(
        f"/api/projects/{pid}/assistant",
        json={"message": "Accept all recommended tech", "context_mode": "tech_stack"},
    ).json()
    assert all(
        r["status"] in ("CONFIRMED", "REJECTED")
        for r in acc["tech_stack"]["recommendations"]
    )


def test_areas_explored_never_exceeds_relevant_areas_and_accepted_tech_persists_in_pdf(client: TestClient):
    """Regression test: '10 of 6' never happens, and accepted tech shows Confirmed (not Pending) in PDF."""
    start = client.post("/api/projects", json={"initial_idea": "I want a dental clinic booking platform."}).json()
    pid = start["project"]["id"]
    total_areas = len(start["project"]["requirement_areas"])

    # Add extra confirmed requirements exceeding total_areas
    for i in range(total_areas + 4):
        client.post(
            f"/api/projects/{pid}/requirements",
            json={
                "area": start["project"]["requirement_areas"][i % total_areas]["name"],
                "title": f"Extra Confirmed Requirement {i}",
                "description": "Explicitly added.",
                "status": "CONFIRMED",
            },
        )

    conv = client.get(f"/api/projects/{pid}/conversation").json()
    metrics = conv["discovery_metrics"]
    assert metrics["areas_explored"] <= metrics["relevant_areas_count"]
    assert metrics["coverage_percent"] <= 100

    # Accept ALL tech stack recommendations individually (like clicking Accept)
    stack = client.get(f"/api/projects/{pid}/tech-stack").json()
    for rec in stack["recommendations"]:
        client.patch(f"/api/projects/{pid}/tech-stack/{rec['id']}", json={"status": "CONFIRMED"})

    # Also test editing/saving the brief afterwards does NOT revert tech status!
    brief_data = client.get(f"/api/projects/{pid}/brief").json()["content_json"]
    # Simulate stale client payload carrying Pending Confirmation
    if brief_data.get("recommended_tech_stack", {}).get("recommendations"):
        brief_data["recommended_tech_stack"]["recommendations"][0]["status"] = "PENDING_CONFIRMATION"
    client.put(f"/api/projects/{pid}/brief", json={"content_json": brief_data, "edited_fields": ["final_notes"]})

    pdf_bytes = client.get(f"/api/projects/{pid}/brief/export/pdf").content
    pdf_text = _extract_pdf_text(pdf_bytes)
    assert "Confirmed" in pdf_text
    assert "Pending Confirmation" not in pdf_text
    assert "Items marked Pending Confirmation" not in pdf_text
