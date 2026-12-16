"""Professional blue-and-white PDF report generator using fpdf2."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import TYPE_CHECKING, Optional

from fpdf import FPDF

from src.analyzer import SkillGapResult
from src.charts import (
    create_category_coverage_chart,
    create_match_donut_chart,
    figure_to_png_bytes,
)

if TYPE_CHECKING:
    from src.resume_analyzer import ResumeAnalysis


def _safe_text(value: object) -> str:
    """Normalize text for built-in PDF Helvetica font (Latin-1 safe)."""
    text = str(value or "")
    replacements = {
        "—": "-",
        "–": "-",
        "·": "|",
        "•": "-",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "→": "->",
        "✓": "[OK]",
        "✔": "[OK]",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class _ReportPDF(FPDF):
    """Custom FPDF layout with consistent header/footer."""

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        self.cell(
            0,
            8,
            f"AI Student Skill Gap Analyzer  |  Page {self.page_no()}/{{nb}}",
            align="C",
        )


def _section_heading(pdf: _ReportPDF, title: str) -> None:
    """Render a styled blue section header."""
    pdf.ln(3)
    pdf.set_fill_color(239, 246, 255)
    pdf.set_draw_color(29, 78, 216)
    pdf.set_text_color(29, 78, 216)
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.cell(0, 8, f"  {_safe_text(title)}", border="L", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)


def generate_pdf_report(
    result: SkillGapResult,
    resume_analysis: Optional["ResumeAnalysis"] = None,
) -> bytes:
    """Generate a complete PDF career readiness report and return raw PDF bytes."""
    pdf = _ReportPDF(orientation="P", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Top Royal Blue Banner
    pdf.set_fill_color(29, 78, 216)
    pdf.rect(0, 0, 210, 30, style="F")
    pdf.set_xy(14, 7)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 17)
    pdf.cell(0, 8, "AI Student Skill Gap Analyzer", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 10)
    generated_at = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    pdf.cell(0, 6, _safe_text(f"Personalized Career Readiness Report  |  Generated {generated_at}"))

    pdf.set_y(36)

    # Student Profile Card
    _section_heading(pdf, "Student Profile & Target Career")
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 9.5)

    p = result.profile
    profile_rows = [
        ("Student Name", p.name or "Not specified", "College / University", p.college or "Not specified"),
        ("Degree", p.degree or "Not specified", "Department", p.department or "Not specified"),
        ("Target Career", p.target_career, "Readiness Tier", result.readiness_level),
    ]
    for l1, v1, l2, v2 in profile_rows:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(32, 6.5, _safe_text(f"{l1}:"), border="LTB", fill=True)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(63, 6.5, _safe_text(v1)[:34], border="TB", fill=True)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(34, 6.5, _safe_text(f"{l2}:"), border="TB", fill=True)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(61, 6.5, _safe_text(v2)[:33], border="RTB", fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)

    # KPI Summary Cards (4 boxes across 190mm)
    kpis = [
        ("Skill Match Score", f"{result.skill_match_score:.1f}%"),
        ("Career Readiness", f"{result.career_readiness_score:.1f}%"),
        ("Matched Skills", f"{len(result.matched_df)} / {len(result.required_df)}"),
        ("Est. Study Time", f"{result.total_estimated_hours} hrs"),
    ]
    start_x = 10
    card_w = 45.5
    gap = 2.6
    y_top = pdf.get_y()
    for idx, (label, val) in enumerate(kpis):
        x = start_x + idx * (card_w + gap)
        pdf.set_fill_color(239, 246, 255)
        pdf.set_draw_color(147, 197, 253)
        pdf.rect(x, y_top, card_w, 18, style="DF")
        pdf.set_xy(x + 2, y_top + 2.5)
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(card_w - 4, 4.5, _safe_text(label), align="C")
        pdf.set_xy(x + 2, y_top + 8)
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(29, 78, 216)
        pdf.cell(card_w - 4, 7, _safe_text(val), align="C")

    pdf.set_xy(pdf.l_margin, y_top + 22)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        pdf.epw,
        5,
        _safe_text(f"Summary: {result.readiness_message}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    if resume_analysis is not None:
        _section_heading(pdf, f"AI Resume Insights ({resume_analysis.filename})")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(15, 23, 42)
        extracted_str = (
            ", ".join(resume_analysis.extracted_skills)
            if resume_analysis.extracted_skills
            else "None detected"
        )
        pdf.multi_cell(
            pdf.epw,
            5,
            _safe_text(f"Extracted Skills: {extracted_str}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        edu_parts = []
        if resume_analysis.detected_college:
            edu_parts.append(f"College: {resume_analysis.detected_college}")
        if resume_analysis.detected_degree:
            edu_parts.append(f"Degree: {resume_analysis.detected_degree}")
        if resume_analysis.detected_department:
            edu_parts.append(f"Department: {resume_analysis.detected_department}")
        if resume_analysis.graduation_year:
            edu_parts.append(f"Graduation Year: {resume_analysis.graduation_year}")
        if edu_parts:
            pdf.multi_cell(
                pdf.epw,
                5,
                _safe_text(" | ".join(edu_parts)),
                new_x="LMARGIN",
                new_y="NEXT",
            )
        if resume_analysis.education_lines:
            edu_summary = " | ".join(resume_analysis.education_lines[:2])
            pdf.multi_cell(
                pdf.epw,
                5,
                _safe_text(f"Education Details: {edu_summary}"),
                new_x="LMARGIN",
                new_y="NEXT",
            )
        if resume_analysis.experience_lines:
            exp_summary = " | ".join(resume_analysis.experience_lines[:3])
            pdf.multi_cell(
                pdf.epw,
                5,
                _safe_text(f"Experience: {exp_summary}"),
                new_x="LMARGIN",
                new_y="NEXT",
            )

    # Ensure enough vertical space for the charts block
    if pdf.get_y() > 195:
        pdf.add_page()

    # Embedded Matplotlib Charts
    _section_heading(pdf, "Visual Skill Gap Analytics")
    donut_fig = create_match_donut_chart(result.skill_match_score, result.career_readiness_score)
    cat_fig = create_category_coverage_chart(result.category_summary_df)

    donut_bytes = figure_to_png_bytes(donut_fig)
    cat_bytes = figure_to_png_bytes(cat_fig)

    chart_y = pdf.get_y()
    pdf.image(BytesIO(donut_bytes), x=10, y=chart_y, w=82)
    pdf.image(BytesIO(cat_bytes), x=95, y=chart_y, w=105)
    pdf.set_y(chart_y + 68)

    # Matched Skills Section
    _section_heading(pdf, f"Matched Skills ({len(result.matched_df)})")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(15, 23, 42)
    if result.matched_df.empty:
        pdf.cell(0, 6, "No required skills matched yet. Start with Phase 1 in your roadmap!", new_x="LMARGIN", new_y="NEXT")
    else:
        matched_list = ", ".join(result.matched_df["skill"].tolist())
        pdf.multi_cell(
            pdf.epw,
            5.5,
            _safe_text(matched_list),
            new_x="LMARGIN",
            new_y="NEXT",
        )

    # Missing Skills Table
    _section_heading(pdf, f"Missing Skills to Learn ({len(result.missing_df)})")
    if result.missing_df.empty:
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(29, 78, 216)
        pdf.cell(0, 6, "Congratulations! You match all required skills for this career.", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.set_fill_color(29, 78, 216)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(75, 7, "Skill", border=1, fill=True)
        pdf.cell(52, 7, "Category", border=1, fill=True)
        pdf.cell(33, 7, "Priority", border=1, fill=True)
        pdf.cell(30, 7, "Demand", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 8.8)
        for idx, row in result.missing_df.iterrows():
            fill = idx % 2 == 0
            pdf.set_fill_color(248, 250, 252) if fill else pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(15, 23, 42)
            pdf.cell(75, 6.5, _safe_text(row["skill"])[:38], border=1, fill=fill)
            pdf.cell(52, 6.5, _safe_text(row["category"])[:26], border=1, fill=fill)
            pdf.cell(33, 6.5, _safe_text(row["importance"]), border=1, fill=fill)
            pdf.cell(30, 6.5, f"{int(row['demand_weight'])}/10", border=1, fill=fill, align="C", new_x="LMARGIN", new_y="NEXT")

    # Learning Recommendations Table
    if not result.recommendations_df.empty:
        _section_heading(pdf, "Personalized Learning Recommendations (Free Resources)")
        pdf.set_fill_color(29, 78, 216)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(48, 7, "Missing Skill", border=1, fill=True)
        pdf.cell(62, 7, "Recommended Resource", border=1, fill=True)
        pdf.cell(36, 7, "Platform", border=1, fill=True)
        pdf.cell(16, 7, "Hours", border=1, fill=True, align="C")
        pdf.cell(28, 7, "Level", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 8.2)
        for idx, row in result.recommendations_df.iterrows():
            fill = idx % 2 == 0
            pdf.set_fill_color(248, 250, 252) if fill else pdf.set_fill_color(255, 255, 255)
            pdf.set_text_color(15, 23, 42)
            pdf.cell(48, 6.5, _safe_text(row["skill"])[:25], border=1, fill=fill)
            pdf.cell(
                62,
                6.5,
                _safe_text(row["resource_title"])[:33],
                border=1,
                fill=fill,
                link=str(row["url"]),
            )
            pdf.cell(36, 6.5, _safe_text(row["platform"])[:19], border=1, fill=fill)
            pdf.cell(16, 6.5, f"{int(row['estimated_hours'])}h", border=1, fill=fill, align="C")
            pdf.cell(
                28,
                6.5,
                _safe_text(row["difficulty"]),
                border=1,
                fill=fill,
                align="C",
                new_x="LMARGIN",
                new_y="NEXT",
            )

    raw_output: Optional[bytes] = bytes(pdf.output())
    if not raw_output:
        raise RuntimeError("Failed to generate PDF report bytes.")
    return raw_output
