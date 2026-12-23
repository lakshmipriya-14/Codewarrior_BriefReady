"""Client-ready ReportLab PDF export for BriefReady project briefs.

Implements:
- Clean white/navy/slate document styling with page numbers (Page X of Y)
- Strict conditional display: empty sections and "no issues found" fillers are omitted
- Non-splitting table rows (NOSPLIT) and headings attached to following content
"""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    CondPageBreak,
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#183153")
TEAL = colors.HexColor("#00897B")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")
AMBER_BG = colors.HexColor("#FFFBEB")
AMBER_BORDER = colors.HexColor("#FCD34D")
BLUE_TEXT = colors.HexColor("#1D4ED8")
EMERALD_TEXT = colors.HexColor("#047857")


def _safe(value: Any) -> str:
    if value is None:
        return ""
    return (
        str(value)
        .strip()
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _clean_text_list(items: Any) -> list[str]:
    if not isinstance(items, list):
        return []
    out: list[str] = []
    for item in items:
        s = str(item or "").strip()
        if s and s.lower() not in ("to be confirmed", "tbc", "none", "n/a"):
            out.append(s)
    return out


class _NumberedCanvas(canvas.Canvas):
    """Two-pass canvas adding crisp running headers (pages 2+) and 'Page X of Y' footers."""

    def __init__(self, *args, project_title: str = "Project Brief", generated_date: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []
        self._project_title = project_title
        self._generated_date = generated_date

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(total_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int):
        page_num = self._pageNumber
        width, height = A4
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(MUTED)

        # Running header on pages 2+
        if page_num > 1:
            self.drawString(18 * mm, height - 11 * mm, self._project_title[:75])
            self.drawRightString(width - 18 * mm, height - 11 * mm, "Project Requirements Brief")
            self.setStrokeColor(BORDER)
            self.setLineWidth(0.5)
            self.line(18 * mm, height - 13.5 * mm, width - 18 * mm, height - 13.5 * mm)

        # Running footer on every page
        self.setStrokeColor(BORDER)
        self.setLineWidth(0.5)
        self.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
        self.drawString(18 * mm, 9.5 * mm, self._generated_date)
        self.drawRightString(width - 18 * mm, 9.5 * mm, f"Page {page_num} of {total_pages}")
        self.restoreState()


def _format_status_label(raw: str) -> str:
    mapping = {
        "CONFIRMED": "Confirmed",
        "MODIFIED": "Modified",
        "PENDING_CONFIRMATION": "Pending Confirmation",
        "REJECTED": "Rejected",
        "UNCLEAR": "To be confirmed",
    }
    return mapping.get((raw or "").upper(), "Pending Confirmation")


def export_brief_pdf(brief_content: dict[str, Any], is_finalized: bool = False) -> bytes:
    """Render a clean, client-ready PDF document with empty sections completely omitted."""
    buffer = io.BytesIO()
    project_title = _safe(brief_content.get("project_title")) or "Project Requirements Brief"
    generated_date = datetime.now(timezone.utc).strftime("%B %d, %Y")
    status_label = "Finalized" if is_finalized else "Draft"

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=19 * mm,
        bottomMargin=19 * mm,
        title=project_title,
        author="BriefReady",
    )

    styles = getSampleStyleSheet()
    kicker_style = ParagraphStyle(
        "BRKicker",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        textColor=TEAL,
        spaceAfter=4,
    )
    title_style = ParagraphStyle(
        "BRTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=25,
        textColor=NAVY,
        spaceAfter=6,
    )
    meta_text_style = ParagraphStyle(
        "BRMetaText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12.5,
        textColor=SLATE,
    )
    meta_label_style = ParagraphStyle(
        "BRMetaLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=NAVY,
    )
    h2_style = ParagraphStyle(
        "BRH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=16,
        textColor=NAVY,
        spaceBefore=14,
        spaceAfter=5,
        keepWithNext=True,
    )
    h2_table_style = ParagraphStyle(
        "BRH2Table",
        parent=h2_style,
        # Avoid ReportLab pushing the heading + entire multi-row table to the next page!
        keepWithNext=False,
    )
    h3_style = ParagraphStyle(
        "BRH3",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "BRBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=SLATE,
        spaceAfter=4,
    )
    cell_style = ParagraphStyle(
        "BRCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=SLATE,
    )
    cell_bold_style = ParagraphStyle(
        "BRCellBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=12,
        textColor=NAVY,
    )
    th_style = ParagraphStyle(
        "BRTh",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )
    note_style = ParagraphStyle(
        "BRNote",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        textColor=MUTED,
        spaceAfter=4,
    )

    story: list[Any] = []
    section_num = 0

    def next_heading(title: str, before_table: bool = False):
        nonlocal section_num
        section_num += 1
        if before_table:
            # Ensure heading + table header + at least 1 row fit; otherwise start cleanly on next page
            story.append(CondPageBreak(38 * mm))
            story.append(Paragraph(f"{section_num}. {title}", h2_table_style))
        else:
            story.append(Paragraph(f"{section_num}. {title}", h2_style))

    def add_bullets(items: list[str]):
        flow_items = [
            ListItem(Paragraph(_safe(item), body_style), leftIndent=12)
            for item in items
        ]
        story.append(ListFlowable(flow_items, bulletType="bullet", start="•", leftIndent=10))

    # ── Document Title Header ──
    story.append(Paragraph("PROJECT REQUIREMENTS BRIEF", kicker_style))
    story.append(Paragraph(project_title, title_style))
    story.append(HRFlowable(width="100%", thickness=1.6, color=TEAL, spaceAfter=10))

    category = _safe(brief_content.get("category"))
    domain = _safe(brief_content.get("domain"))
    meta_rows = [
        [
            Paragraph("Document Status", meta_label_style),
            Paragraph(f"{status_label} (v{brief_content.get('version', 1)})", meta_text_style),
            Paragraph("Date", meta_label_style),
            Paragraph(generated_date, meta_text_style),
        ]
    ]
    if category or domain:
        meta_rows.append(
            [
                Paragraph("Category", meta_label_style),
                Paragraph(category or "To be confirmed", meta_text_style),
                Paragraph("Domain", meta_label_style),
                Paragraph(domain or "To be confirmed", meta_text_style),
            ]
        )
    meta_table = Table(meta_rows, colWidths=[32 * mm, 55 * mm, 32 * mm, 55 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 6))

    # ── 1. Project Overview ──
    overview = _safe(brief_content.get("project_overview"))
    if overview and overview.lower() != "to be confirmed":
        next_heading("Project Overview")
        story.append(Paragraph(overview, body_style))

    # ── 2. Objectives ──
    objectives = _clean_text_list(brief_content.get("project_objectives"))
    if objectives:
        next_heading("Objectives")
        add_bullets(objectives)

    # ── 3. Target Users ──
    target_users = _clean_text_list(brief_content.get("target_users"))
    if target_users:
        next_heading("Target Users")
        add_bullets(target_users)

    # ── 4. Confirmed Functional Requirements (non-splitting rows!) ──
    confirmed = [
        r for r in (brief_content.get("confirmed_requirements") or [])
        if isinstance(r, dict) and (r.get("title") or r.get("description"))
    ]
    if confirmed:
        next_heading("Confirmed Functional Requirements", before_table=True)
        rows = [[
            Paragraph("Area", th_style),
            Paragraph("Requirement", th_style),
            Paragraph("Source Evidence", th_style),
        ]]
        for r in confirmed:
            ev = _safe(r.get("source_evidence"))
            desc = _safe(r.get("description"))
            req_html = f"<b>{_safe(r.get('title'))}</b>"
            if desc:
                req_html += f"<br/>{desc}"
            rows.append([
                Paragraph(_safe(r.get("area")), cell_bold_style),
                Paragraph(req_html, cell_style),
                Paragraph(f'"{ev}"' if ev else "Confirmed during review", cell_style),
            ])
        tbl = Table(rows, colWidths=[33 * mm, 87 * mm, 54 * mm], repeatRows=1, splitByRow=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        # Apply NOSPLIT row-by-row so rows never split across pages while long tables flow cleanly
        row_styles = [("NOSPLIT", (0, i), (-1, i)) for i in range(len(rows))]
        tbl.setStyle(TableStyle(row_styles))
        story.append(tbl)

    # ── 5. Non-Functional Requirements ──
    nfr = _clean_text_list(brief_content.get("non_functional_requirements"))
    if nfr:
        next_heading("Non-Functional Requirements")
        add_bullets(nfr)

    # ── 6. Features and Modules ──
    features = _clean_text_list(brief_content.get("features_and_modules"))
    if features:
        next_heading("Features and Modules")
        add_bullets(features)

    # ── 7. Pages and User Roles ──
    pages = _clean_text_list(brief_content.get("pages_and_screens"))
    roles = _clean_text_list(brief_content.get("user_roles"))
    if pages or roles:
        next_heading("Pages and User Roles", before_table=bool(pages and roles))
        if pages and roles:
            max_len = max(len(pages), len(roles))
            pr_rows = [[Paragraph("Pages & Screens", th_style), Paragraph("User Roles", th_style)]]
            for i in range(max_len):
                pr_rows.append([
                    Paragraph(_safe(pages[i]) if i < len(pages) else "", cell_style),
                    Paragraph(_safe(roles[i]) if i < len(roles) else "", cell_style),
                ])
            pr_tbl = Table(pr_rows, colWidths=[105 * mm, 69 * mm], repeatRows=1, splitByRow=1)
            pr_tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("LEFTPADDING", (0, 0), (-1, -1), 7),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ]
                    + [("NOSPLIT", (0, i), (-1, i)) for i in range(len(pr_rows))]
                )
            )
            story.append(pr_tbl)
        elif pages:
            story.append(Paragraph("Pages & Screens", h3_style))
            add_bullets(pages)
        else:
            story.append(Paragraph("User Roles", h3_style))
            add_bullets(roles)

    # ── 8. Recommended Technology Stack (excluding rejected items) ──
    stack = brief_content.get("recommended_tech_stack") or {}
    active_recs = [
        r for r in (stack.get("recommendations") or [])
        if isinstance(r, dict) and r.get("status") != "REJECTED" and r.get("technology_name")
    ]
    if active_recs:
        next_heading("Recommended Technology Stack", before_table=True)
        if stack.get("summary"):
            story.append(Paragraph(_safe(stack["summary"]), body_style))
        if any(r.get("status") == "PENDING_CONFIRMATION" for r in active_recs):
            story.append(
                Paragraph(
                    "Items marked Pending Confirmation are advisory recommendations for this project and require approval before finalizing technical scope.",
                    note_style,
                )
            )
        ts_rows = [[
            Paragraph("Category", th_style),
            Paragraph("Technology & Purpose", th_style),
            Paragraph("Reason & Alternatives", th_style),
            Paragraph("Status", th_style),
        ]]
        for r in active_recs:
            tech_html = f"<b>{_safe(r.get('technology_name'))}</b>"
            if r.get("purpose"):
                tech_html += f"<br/>{_safe(r.get('purpose'))}"
            if r.get("user_note"):
                tech_html += f"<br/><i>Note: {_safe(r.get('user_note'))}</i>"

            reason_html = _safe(r.get("reason"))
            alts = [a.get("name") for a in (r.get("alternatives") or []) if isinstance(a, dict) and a.get("name")]
            if alts:
                reason_html += f"<br/><i>Alternatives: {_safe(', '.join(alts))}</i>"

            status_raw = str(r.get("status", "PENDING_CONFIRMATION")).upper()
            st_color = "#047857" if status_raw in ("CONFIRMED", "MODIFIED") else "#1D4ED8"
            status_html = f'<font color="{st_color}"><b>{_format_status_label(status_raw)}</b></font>'

            ts_rows.append([
                Paragraph(_safe(r.get("category")), cell_bold_style),
                Paragraph(tech_html, cell_style),
                Paragraph(reason_html, cell_style),
                Paragraph(status_html, cell_style),
            ])
        ts_tbl = Table(ts_rows, colWidths=[30 * mm, 52 * mm, 64 * mm, 28 * mm], repeatRows=1, splitByRow=1)
        ts_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
                ]
                + [("NOSPLIT", (0, i), (-1, i)) for i in range(len(ts_rows))]
            )
        )
        story.append(ts_tbl)

    # ── 9. Deliverables ──
    deliverables = _clean_text_list(brief_content.get("deliverables_checklist"))
    if deliverables:
        next_heading("Deliverables")
        add_bullets(deliverables)

    # ── 10. Acceptance Criteria ──
    acceptance = _clean_text_list(brief_content.get("acceptance_criteria"))
    if acceptance:
        next_heading("Acceptance Criteria")
        add_bullets(acceptance)

    # ── 11. Pending Decisions (ONLY shown when real unresolved items exist!) ──
    unresolved = [
        u for u in (brief_content.get("unresolved_decisions") or [])
        if isinstance(u, dict) and u.get("title")
    ]
    missing = [
        m for m in (brief_content.get("missing_information") or [])
        if isinstance(m, dict) and m.get("title")
    ]
    pending_suggestions = [
        p for p in (brief_content.get("pending_confirmation_suggestions") or [])
        if isinstance(p, dict) and p.get("title")
    ]

    if unresolved or missing or pending_suggestions:
        next_heading("Pending Decisions", before_table=True)
        pd_rows = [[
            Paragraph("Type", th_style),
            Paragraph("Item", th_style),
            Paragraph("Action Needed", th_style),
        ]]
        for u in unresolved:
            pd_rows.append([
                Paragraph("Needs Clarification", cell_bold_style),
                Paragraph(f"<b>{_safe(u.get('title'))}</b><br/>{_safe(u.get('area'))}", cell_style),
                Paragraph(_safe(u.get("detail") or "To be confirmed"), cell_style),
            ])
        for m in missing:
            pd_rows.append([
                Paragraph("To Be Confirmed", cell_bold_style),
                Paragraph(f"<b>{_safe(m.get('title'))}</b><br/>{_safe(m.get('area'))}", cell_style),
                Paragraph(_safe(m.get("detail") or "To be confirmed"), cell_style),
            ])
        for p in pending_suggestions:
            pd_rows.append([
                Paragraph("Optional Suggestion", cell_bold_style),
                Paragraph(f"<b>{_safe(p.get('title'))}</b><br/>{_safe(p.get('area'))}", cell_style),
                Paragraph(_safe(p.get("description") or "Confirm whether to include in scope."), cell_style),
            ])
        pd_tbl = Table(pd_rows, colWidths=[33 * mm, 55 * mm, 86 * mm], repeatRows=1, splitByRow=1)
        pd_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("BACKGROUND", (0, 1), (-1, -1), AMBER_BG),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, AMBER_BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 5.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
                + [("NOSPLIT", (0, i), (-1, i)) for i in range(len(pd_rows))]
            )
        )
        story.append(pd_tbl)

    # ── Final Notes (only if provided) ──
    final_notes = _safe(brief_content.get("final_notes"))
    if final_notes:
        next_heading("Additional Notes")
        story.append(Paragraph(final_notes, body_style))

    def _canvas_factory(*args, **kwargs):
        return _NumberedCanvas(
            *args,
            project_title=str(brief_content.get("project_title") or "Project Brief"),
            generated_date=generated_date,
            **kwargs,
        )

    doc.build(story, canvasmaker=_canvas_factory)
    return buffer.getvalue()
