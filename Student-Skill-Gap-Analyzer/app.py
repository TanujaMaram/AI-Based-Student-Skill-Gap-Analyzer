"""AI Student Skill Gap Analyzer - Main Streamlit Application."""

from __future__ import annotations

import html
from typing import List

import pandas as pd
import streamlit as st

from src.analyzer import SkillGapResult, StudentProfile, analyze_skill_gap
from src.charts import (
    create_career_comparison_chart,
    create_category_coverage_chart,
    create_match_donut_chart,
    create_missing_priority_chart,
)
from src.data_loader import (
    CAREER_OPTIONS,
    DEGREE_OPTIONS,
    DEPARTMENT_OPTIONS,
    SAMPLE_PROFILES,
    get_all_catalog_skills,
    load_career_skills,
    load_learning_resources,
    parse_custom_skills,
)
from src.pdf_report import generate_pdf_report
from src.resume_analyzer import (
    ResumeAnalysis,
    ResumeExtractionError,
    analyze_resume_pdf,
)
from src.styles import CUSTOM_CSS

st.set_page_config(
    page_title="AI Student Skill Gap Analyzer",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_PAGES = [
    "Student Profile & Career",
    "Skill Gap Dashboard",
    "Learning Recommendations",
    "Career Explorer & Dataset",
]


@st.cache_data(show_spinner=False)
def _get_datasets() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load and cache career skills and learning resource datasets."""
    return load_career_skills(), load_learning_resources()


def _init_session_state() -> None:
    """Initialize default session state values and apply any pending navigation."""
    defaults = {
        "nav_page": NAV_PAGES[0],
        "pending_nav_page": None,
        "student_name": "",
        "student_college": "",
        "student_degree": DEGREE_OPTIONS[0],
        "student_department": DEPARTMENT_OPTIONS[0],
        "student_graduation_year": "",
        "profile_sync_version": 0,
        "target_career": CAREER_OPTIONS[0],
        "selected_skills": [],
        "custom_skills_text": "",
        "analysis_result": None,
        "pdf_bytes": None,
        "resume_analysis": None,
        "resume_error": "",
        "last_resume_sig": None,
        "form_error": "",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    pending_page = st.session_state.get("pending_nav_page")
    if pending_page in NAV_PAGES:
        st.session_state["nav_page"] = pending_page
        st.session_state["pending_nav_page"] = None


def _apply_sample_profile(sample_key: str, career_df: pd.DataFrame, resources_df: pd.DataFrame) -> None:
    """Populate session state from a sample student profile and run analysis."""
    sample = SAMPLE_PROFILES[sample_key]
    st.session_state["student_name"] = str(sample["name"])
    st.session_state["student_college"] = str(sample["college"])
    st.session_state["student_degree"] = str(sample["degree"])
    st.session_state["student_department"] = str(sample["department"])
    st.session_state["student_graduation_year"] = ""
    st.session_state["profile_sync_version"] = int(st.session_state.get("profile_sync_version", 0)) + 1
    st.session_state["target_career"] = str(sample["career"])
    st.session_state["selected_skills"] = list(sample["skills"])  # type: ignore[arg-type]
    st.session_state["custom_skills_text"] = ""
    st.session_state["resume_analysis"] = None
    st.session_state["resume_error"] = ""
    st.session_state["last_resume_sig"] = None
    st.session_state["form_error"] = ""

    profile = StudentProfile(
        name=st.session_state["student_name"],
        college=st.session_state["student_college"],
        degree=st.session_state["student_degree"],
        department=st.session_state["student_department"],
        target_career=st.session_state["target_career"],
        skills=st.session_state["selected_skills"],
    )
    result = analyze_skill_gap(profile, career_df, resources_df)
    st.session_state["analysis_result"] = result
    st.session_state["pdf_bytes"] = generate_pdf_report(result)


def _reset_profile() -> None:
    """Reset student profile and analysis results."""
    st.session_state["student_name"] = ""
    st.session_state["student_college"] = ""
    st.session_state["student_degree"] = DEGREE_OPTIONS[0]
    st.session_state["student_department"] = DEPARTMENT_OPTIONS[0]
    st.session_state["student_graduation_year"] = ""
    st.session_state["profile_sync_version"] = int(st.session_state.get("profile_sync_version", 0)) + 1
    st.session_state["target_career"] = CAREER_OPTIONS[0]
    st.session_state["selected_skills"] = []
    st.session_state["custom_skills_text"] = ""
    st.session_state["analysis_result"] = None
    st.session_state["pdf_bytes"] = None
    st.session_state["resume_analysis"] = None
    st.session_state["resume_error"] = ""
    st.session_state["last_resume_sig"] = None
    st.session_state["form_error"] = ""


def _process_uploaded_resume(
    uploaded_file: object,
    career_df: pd.DataFrame,
    resources_df: pd.DataFrame,
) -> None:
    """Parse uploaded PDF resume, populate skills/profile, and run skill gap analysis."""
    file_bytes = uploaded_file.getvalue()  # type: ignore[attr-defined]
    file_name = str(uploaded_file.name)  # type: ignore[attr-defined]
    file_sig = (file_name, len(file_bytes))

    if st.session_state.get("last_resume_sig") == file_sig:
        return

    st.session_state["last_resume_sig"] = file_sig
    st.session_state["resume_error"] = ""

    try:
        all_skills = get_all_catalog_skills(career_df)
        resume_data = analyze_resume_pdf(file_bytes, file_name, all_skills)
        st.session_state["resume_analysis"] = resume_data

        # Populate profile fields from resume when available; never insert fake placeholders
        st.session_state["student_name"] = resume_data.candidate_name or ""
        st.session_state["student_college"] = resume_data.detected_college or ""
        st.session_state["student_graduation_year"] = resume_data.graduation_year or ""
        st.session_state["profile_sync_version"] = int(st.session_state.get("profile_sync_version", 0)) + 1

        if resume_data.detected_degree in DEGREE_OPTIONS:
            st.session_state["student_degree"] = resume_data.detected_degree
        if resume_data.detected_department in DEPARTMENT_OPTIONS:
            st.session_state["student_department"] = resume_data.detected_department

        st.session_state["selected_skills"] = list(resume_data.catalog_skills)
        st.session_state["custom_skills_text"] = ", ".join(resume_data.domain_skills)

        combined_skills = list(resume_data.extracted_skills)
        profile = StudentProfile(
            name=st.session_state["student_name"],
            college=st.session_state["student_college"],
            degree=st.session_state["student_degree"],
            department=st.session_state["student_department"],
            target_career=st.session_state["target_career"],
            skills=combined_skills,
        )
        result = analyze_skill_gap(profile, career_df, resources_df)
        st.session_state["analysis_result"] = result
        st.session_state["pdf_bytes"] = generate_pdf_report(result, resume_analysis=resume_data)
        st.session_state["pending_nav_page"] = "Skill Gap Dashboard"
        st.rerun()
    except ResumeExtractionError as exc:
        st.session_state["resume_analysis"] = None
        st.session_state["resume_error"] = str(exc)
    except Exception as exc:  # noqa: BLE001
        st.session_state["resume_analysis"] = None
        st.session_state["resume_error"] = f"Unexpected error reading PDF resume: {exc}"


def _render_sidebar(career_df: pd.DataFrame, resources_df: pd.DataFrame) -> str:
    """Render sidebar branding, navigation, resume upload, and live student summary."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <h2>🎓 AI Student Skill Gap Analyzer</h2>
                <p>Compare your skills with industry demand &amp; build a learning plan.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Navigation",
            NAV_PAGES,
            key="nav_page",
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.markdown("### 📄 AI Resume Analyzer")
        st.caption("Upload a PDF resume to auto-extract skills, education & experience.")
        uploaded_resume = st.file_uploader(
            "Upload PDF Resume",
            type=["pdf"],
            key="resume_uploader",
            help="Supports text-based PDF resumes. Scanned or encrypted PDFs are detected safely.",
        )

        if uploaded_resume is not None:
            _process_uploaded_resume(uploaded_resume, career_df, resources_df)

        if st.session_state.get("resume_error"):
            st.error(st.session_state["resume_error"])

        resume_data: ResumeAnalysis | None = st.session_state.get("resume_analysis")
        if resume_data is not None:
            st.success(
                f"Extracted **{len(resume_data.extracted_skills)}** skills from `{resume_data.filename}`."
            )
            if st.button("Clear Resume Data", key="clear_resume_btn", use_container_width=True):
                st.session_state["resume_analysis"] = None
                st.session_state["resume_error"] = ""
                st.session_state["last_resume_sig"] = None
                st.rerun()

        result: SkillGapResult | None = st.session_state.get("analysis_result")
        if result is not None:
            student_display = html.escape(result.profile.name or "Student")
            career_display = html.escape(result.profile.target_career)
            st.markdown(
                f"""
                <div class="sidebar-status-card">
                    <div class="sidebar-status-title">Active Analysis</div>
                    <div style="font-weight:700; color:#0F172A; font-size:0.95rem;">{student_display}</div>
                    <div style="color:#475569; font-size:0.83rem; margin-bottom:0.5rem;">Target: {career_display}</div>
                    <div style="display:flex; justify-content:space-between; font-size:0.84rem;">
                        <span>Skill Match:</span>
                        <strong style="color:#1D4ED8;">{result.skill_match_score:.1f}%</strong>
                    </div>
                    <div style="display:flex; justify-content:space-between; font-size:0.84rem;">
                        <span>Readiness:</span>
                        <strong style="color:#1D4ED8;">{result.career_readiness_score:.1f}%</strong>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            pdf_bytes = st.session_state.get("pdf_bytes")
            if pdf_bytes:
                safe_name = (result.profile.name or "student").strip().lower().replace(" ", "_")
                st.download_button(
                    label="📄 Download PDF Report",
                    data=pdf_bytes,
                    file_name=f"skill_gap_report_{safe_name}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
        else:
            st.info("Fill in your student profile or load a sample profile to view your dashboard.")

        st.divider()
        st.caption(
            f"Dataset covers **{len(CAREER_OPTIONS)} careers** and "
            f"**{len(get_all_catalog_skills(career_df))} industry skills**."
        )

    return selected_page


def _render_hero(title: str, subtitle: str) -> None:
    """Render top blue gradient banner."""
    st.markdown(
        f"""
        <div class="hero-banner">
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_profile_page(career_df: pd.DataFrame, resources_df: pd.DataFrame) -> None:
    """Render Student Profile & Career Selection form."""
    _render_hero(
        "AI Student Skill Gap Analyzer",
        "Enter your academic details, technical skills, and dream career to generate an AI-powered readiness report.",
    )

    if st.session_state.get("resume_analysis") is not None:
        r_data: ResumeAnalysis = st.session_state["resume_analysis"]
        st.info(
            f"📄 Auto-populated skills and education details from **{r_data.filename}** "
            f"({len(r_data.extracted_skills)} skills detected). You can refine any field below."
        )
        if not r_data.detected_college and not st.session_state.get("student_college"):
            st.warning(
                "College name could not be automatically identified from your resume. "
                "Please enter your **College / University** manually below."
            )

    # Quick-start sample buttons
    st.markdown("#### Quick Start for Beginners")
    st.caption("New here? Load a sample student profile with one click, or enter your own details below.")
    sample_cols = st.columns([1.2, 1.2, 1.2, 0.8])
    sample_keys = list(SAMPLE_PROFILES.keys())
    for idx, key in enumerate(sample_keys):
        with sample_cols[idx]:
            if st.button(f"Load {key.split(' (')[0]}", key=f"sample_{idx}", use_container_width=True):
                _apply_sample_profile(key, career_df, resources_df)
                st.session_state["pending_nav_page"] = "Skill Gap Dashboard"
                st.rerun()
    with sample_cols[3]:
        if st.button("Reset Form", key="reset_btn", use_container_width=True):
            _reset_profile()
            st.rerun()

    st.markdown("---")

    all_skills = get_all_catalog_skills(career_df)

    ver = int(st.session_state.get("profile_sync_version", 0))
    with st.form("student_profile_form", clear_on_submit=False):
        col_left, col_right = st.columns([1.05, 1.15], gap="large")

        with col_left:
            st.markdown("#### 1. Student Details")
            name = st.text_input(
                "Full Name *",
                value=st.session_state["student_name"],
                key=f"profile_name_{ver}",
                placeholder="e.g., Ananya Gupta",
            )
            college = st.text_input(
                "College / University *",
                value=st.session_state["student_college"],
                key=f"profile_college_{ver}",
                placeholder="e.g., ABC Institute of Technology",
            )
            deg_col, dept_col = st.columns(2)
            with deg_col:
                degree_idx = (
                    DEGREE_OPTIONS.index(st.session_state["student_degree"])
                    if st.session_state["student_degree"] in DEGREE_OPTIONS
                    else 0
                )
                degree = st.selectbox(
                    "Degree",
                    DEGREE_OPTIONS,
                    index=degree_idx,
                    key=f"profile_degree_{ver}",
                )
            with dept_col:
                dept_idx = (
                    DEPARTMENT_OPTIONS.index(st.session_state["student_department"])
                    if st.session_state["student_department"] in DEPARTMENT_OPTIONS
                    else 0
                )
                department = st.selectbox(
                    "Department",
                    DEPARTMENT_OPTIONS,
                    index=dept_idx,
                    key=f"profile_dept_{ver}",
                )
            graduation_year = st.text_input(
                "Graduation Year (optional)",
                value=st.session_state["student_graduation_year"],
                key=f"profile_grad_{ver}",
                placeholder="e.g., 2026",
            )

        with col_right:
            st.markdown("#### 2. Target Career & Technical Skills")
            career_idx = (
                CAREER_OPTIONS.index(st.session_state["target_career"])
                if st.session_state["target_career"] in CAREER_OPTIONS
                else 0
            )
            target_career = st.selectbox(
                "Select Target Career *",
                CAREER_OPTIONS,
                index=career_idx,
                key=f"profile_career_{ver}",
                help="Choose the career path you want to compare your skills against.",
            )

            role_desc = career_df[career_df["career"] == target_career]["role_description"].iloc[0]
            st.caption(f"**Role Focus:** {role_desc}")

            selected_skills = st.multiselect(
                "Select Your Current Technical Skills *",
                options=all_skills,
                default=[s for s in st.session_state["selected_skills"] if s in all_skills],
                key=f"profile_skills_{ver}",
                placeholder="Search and select skills (e.g., Python, SQL, HTML, Git)...",
            )
            custom_skills_text = st.text_input(
                "Additional / Custom Skills (optional, comma-separated)",
                value=st.session_state["custom_skills_text"],
                key=f"profile_custom_{ver}",
                placeholder="e.g., js, sklearn, Docker, Flask",
                help="Common abbreviations like js, py, dsa, sklearn, git are automatically recognized.",
            )

        submitted = st.form_submit_button(
            "🚀 Analyze My Skill Gap",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        combined_skills: List[str] = list(selected_skills) + parse_custom_skills(custom_skills_text)
        if not name.strip():
            st.error("Please enter your **Full Name** before running the analysis.")
            return
        if not college.strip():
            st.error("Please enter your **College / University** before running the analysis.")
            return
        if not combined_skills:
            st.error(
                "Please select or enter **at least one technical skill** so we can calculate your skill match."
            )
            return

        try:
            st.session_state["student_name"] = name.strip()
            st.session_state["student_college"] = college.strip()
            st.session_state["student_degree"] = degree
            st.session_state["student_department"] = department
            st.session_state["student_graduation_year"] = graduation_year.strip()
            st.session_state["target_career"] = target_career
            st.session_state["selected_skills"] = list(selected_skills)
            st.session_state["custom_skills_text"] = custom_skills_text.strip()

            profile = StudentProfile(
                name=name.strip(),
                college=college.strip(),
                degree=degree,
                department=department,
                target_career=target_career,
                skills=combined_skills,
            )
            result = analyze_skill_gap(profile, career_df, resources_df)
            pdf_bytes = generate_pdf_report(
                result,
                resume_analysis=st.session_state.get("resume_analysis"),
            )
            st.session_state["analysis_result"] = result
            st.session_state["pdf_bytes"] = pdf_bytes
            st.session_state["pending_nav_page"] = "Skill Gap Dashboard"
            st.rerun()
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not complete skill gap analysis: {exc}")


def _render_dashboard_page(career_df: pd.DataFrame, resources_df: pd.DataFrame) -> None:
    """Render the main Skill Gap Dashboard with KPIs, charts, skills, and PDF download."""
    result: SkillGapResult | None = st.session_state.get("analysis_result")
    if result is None:
        _render_hero(
            "Skill Gap Dashboard",
            "Complete your profile or load a sample student to see your interactive skill analytics.",
        )
        st.warning("No analysis available yet. Go to **Student Profile & Career** to start.")
        if st.button("Go to Student Profile", type="primary"):
            st.session_state["pending_nav_page"] = "Student Profile & Career"
            st.rerun()
        return

    p = result.profile
    display_name = p.name.strip() if p.name and p.name.strip() else "Student Profile"
    subtitle_parts = [f"{p.degree} in {p.department}"]
    if p.college and p.college.strip():
        subtitle_parts.append(p.college.strip())
    if st.session_state.get("student_graduation_year"):
        subtitle_parts.append(f"Class of {st.session_state['student_graduation_year']}")
    subtitle_parts.append(result.role_description)
    _render_hero(
        f"{display_name} — {p.target_career} Readiness",
        " • ".join(subtitle_parts),
    )

    if result.unrecognized_skills:
        st.info(
            "Custom skills not in the target career taxonomy were preserved in your profile: "
            + ", ".join(result.unrecognized_skills)
        )

    # Top KPI Row
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Skill Match Score</div>
                <div class="kpi-value">{result.skill_match_score:.1f}%</div>
                <div class="kpi-sub">Exact industry skill match</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Career Readiness Score</div>
                <div class="kpi-value">{result.career_readiness_score:.1f}%</div>
                <div class="kpi-sub">Tier: <strong>{html.escape(result.readiness_level)}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Matched Skills</div>
                <div class="kpi-value">{len(result.matched_df)} / {len(result.required_df)}</div>
                <div class="kpi-sub">TF-IDF Similarity: {result.tfidf_similarity_score:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Skills to Learn</div>
                <div class="kpi-value">{len(result.missing_df)}</div>
                <div class="kpi-sub">Est. learning time: ~{result.total_estimated_hours} hrs</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("")
    st.info(f"**Coach Insight:** {result.readiness_message}")

    # Action bar: Switch career quickly or Download PDF
    act_col1, act_col2, act_col3 = st.columns([1.4, 1.0, 1.0])
    with act_col1:
        quick_career = st.selectbox(
            "Try another target career with your current skills:",
            CAREER_OPTIONS,
            index=CAREER_OPTIONS.index(p.target_career),
            key="dashboard_quick_career",
        )
        if quick_career != p.target_career:
            updated_profile = StudentProfile(
                name=p.name,
                college=p.college,
                degree=p.degree,
                department=p.department,
                target_career=quick_career,
                skills=p.skills,
            )
            new_result = analyze_skill_gap(updated_profile, career_df, resources_df)
            st.session_state["target_career"] = quick_career
            st.session_state["analysis_result"] = new_result
            st.session_state["pdf_bytes"] = generate_pdf_report(
                new_result,
                resume_analysis=st.session_state.get("resume_analysis"),
            )
            st.rerun()

    with act_col2:
        st.markdown("<div style='height: 1.7rem;'></div>", unsafe_allow_html=True)
        if st.button("📚 View Learning Roadmap", use_container_width=True):
            st.session_state["pending_nav_page"] = "Learning Recommendations"
            st.rerun()

    with act_col3:
        st.markdown("<div style='height: 1.7rem;'></div>", unsafe_allow_html=True)
        pdf_bytes = st.session_state.get("pdf_bytes") or generate_pdf_report(
            result,
            resume_analysis=st.session_state.get("resume_analysis"),
        )
        safe_name = (p.name or "student").strip().lower().replace(" ", "_")
        st.download_button(
            label="📄 Download PDF Report",
            data=pdf_bytes,
            file_name=f"skill_gap_report_{safe_name}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    # Resume Insights Card (shown when a PDF resume was uploaded)
    resume_data: ResumeAnalysis | None = st.session_state.get("resume_analysis")
    if resume_data is not None:
        st.markdown('<div class="white-card">', unsafe_allow_html=True)
        st.markdown(
            f'<div class="card-header-title">📄 AI Resume Insights — {html.escape(resume_data.filename)} ({resume_data.page_count} page(s))</div>',
            unsafe_allow_html=True,
        )
        r1, r2, r3 = st.columns([1.2, 1.0, 1.0], gap="medium")
        with r1:
            st.markdown("**Extracted Technical Skills**")
            if resume_data.extracted_skills:
                ext_pills = "".join(
                    f'<span class="skill-pill-matched">{html.escape(sk)}</span>'
                    for sk in resume_data.extracted_skills
                )
                st.markdown(f'<div class="pill-container">{ext_pills}</div>', unsafe_allow_html=True)
            else:
                st.caption("No known technical skills detected in the uploaded PDF.")
        with r2:
            st.markdown("**Extracted Education**")
            st.markdown(
                f"- **College:** {html.escape(resume_data.detected_college) if resume_data.detected_college else '_Not detected (enter manually in Profile)_'}"
            )
            if resume_data.detected_degree:
                st.markdown(f"- **Degree:** {html.escape(resume_data.detected_degree)}")
            if resume_data.detected_department:
                st.markdown(f"- **Department:** {html.escape(resume_data.detected_department)}")
            if resume_data.graduation_year:
                st.markdown(f"- **Graduation Year:** {html.escape(resume_data.graduation_year)}")
            if resume_data.education_lines:
                for line in resume_data.education_lines[:2]:
                    st.caption(line)
            elif not any(
                [
                    resume_data.detected_college,
                    resume_data.detected_degree,
                    resume_data.detected_department,
                    resume_data.graduation_year,
                ]
            ):
                st.caption("No explicit education section detected.")
        with r3:
            st.markdown("**Extracted Experience / Projects**")
            if resume_data.experience_lines:
                for line in resume_data.experience_lines[:4]:
                    st.markdown(f"- {html.escape(line)}")
            else:
                st.caption("No explicit experience section detected.")
        st.markdown("</div>", unsafe_allow_html=True)

    # Charts Row 1
    c1, c2 = st.columns([0.9, 1.1], gap="medium")
    with c1:
        st.markdown('<div class="white-card">', unsafe_allow_html=True)
        donut_fig = create_match_donut_chart(result.skill_match_score, result.career_readiness_score)
        st.pyplot(donut_fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="white-card">', unsafe_allow_html=True)
        cat_fig = create_category_coverage_chart(result.category_summary_df)
        st.pyplot(cat_fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Charts Row 2
    c3, c4 = st.columns(2, gap="medium")
    with c3:
        st.markdown('<div class="white-card">', unsafe_allow_html=True)
        missing_fig = create_missing_priority_chart(result.missing_df)
        st.pyplot(missing_fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c4:
        st.markdown('<div class="white-card">', unsafe_allow_html=True)
        comp_fig = create_career_comparison_chart(result.career_comparison_df, p.target_career)
        st.pyplot(comp_fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Matched vs Missing Skills Cards
    m_col, gap_col = st.columns(2, gap="medium")
    with m_col:
        st.markdown('<div class="white-card">', unsafe_allow_html=True)
        st.markdown(
            f'<div class="card-header-title">✅ Matched Skills ({len(result.matched_df)})</div>',
            unsafe_allow_html=True,
        )
        if result.matched_df.empty:
            st.write("No required skills matched yet — check the Learning Recommendations tab to get started!")
        else:
            pills_html = "".join(
                f'<span class="skill-pill-matched">✓ {html.escape(row["skill"])}</span>'
                for _, row in result.matched_df.iterrows()
            )
            st.markdown(f'<div class="pill-container">{pills_html}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with gap_col:
        st.markdown('<div class="white-card">', unsafe_allow_html=True)
        st.markdown(
            f'<div class="card-header-title">📌 Missing Skills ({len(result.missing_df)})</div>',
            unsafe_allow_html=True,
        )
        if result.missing_df.empty:
            st.success("Awesome! You already have every skill listed for this career.")
        else:
            pill_classes = {
                "Essential": "skill-pill-missing-essential",
                "Important": "skill-pill-missing-important",
                "Recommended": "skill-pill-missing-recommended",
            }
            pills_html = "".join(
                f'<span class="{pill_classes.get(row["importance"], "skill-pill-missing-important")}">'
                f'{html.escape(row["skill"])} · {html.escape(row["importance"])}</span>'
                for _, row in result.missing_df.iterrows()
            )
            st.markdown(f'<div class="pill-container">{pills_html}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # Detailed Table
    with st.expander("View Complete Skill Breakdown Table", expanded=False):
        display_df = result.required_df[
            ["skill", "category", "importance", "demand_weight", "is_matched"]
        ].copy()
        display_df["Status"] = display_df["is_matched"].map({True: "Matched", False: "Missing"})
        display_df = display_df.drop(columns=["is_matched"]).rename(
            columns={
                "skill": "Skill",
                "category": "Category",
                "importance": "Priority",
                "demand_weight": "Industry Demand (1-10)",
            }
        )
        st.dataframe(display_df, use_container_width=True, hide_index=True)


def _render_recommendations_page() -> None:
    """Render personalized learning resources for every missing skill."""
    result: SkillGapResult | None = st.session_state.get("analysis_result")
    if result is None:
        _render_hero(
            "Learning Recommendations",
            "Analyze your skill gap first to receive free, curated learning resources for every missing skill.",
        )
        st.warning("No analysis available yet. Go to **Student Profile & Career** first.")
        return

    _render_hero(
        f"Learning Roadmap for {result.profile.target_career}",
        f"Curated free resources for all {len(result.missing_df)} missing skills (~{result.total_estimated_hours} total study hours).",
    )

    rec_df = result.recommendations_df
    if rec_df.empty:
        st.success(
            "You have matched 100% of the skills required for this role! "
            "Focus on building capstone projects and practicing technical interviews."
        )
        return

    # Filters
    f1, f2, f3 = st.columns([1, 1, 1.2])
    with f1:
        phases = ["All Phases"] + sorted(rec_df["roadmap_phase"].unique().tolist())
        selected_phase = st.selectbox("Filter by Roadmap Phase", phases)
    with f2:
        difficulties = ["All Levels"] + sorted(rec_df["difficulty"].unique().tolist())
        selected_diff = st.selectbox("Filter by Difficulty", difficulties)
    with f3:
        search_q = st.text_input("Search Skill or Resource", placeholder="e.g., Docker, React, SQL")

    filtered = rec_df.copy()
    if selected_phase != "All Phases":
        filtered = filtered[filtered["roadmap_phase"] == selected_phase]
    if selected_diff != "All Levels":
        filtered = filtered[filtered["difficulty"] == selected_diff]
    if search_q.strip():
        q = search_q.strip().lower()
        filtered = filtered[
            filtered["skill"].str.lower().str.contains(q)
            | filtered["resource_title"].str.lower().str.contains(q)
            | filtered["platform"].str.lower().str.contains(q)
        ]

    # Export Roadmap CSV + PDF buttons
    dl1, dl2 = st.columns(2)
    with dl1:
        csv_bytes = filtered[
            ["roadmap_phase", "skill", "importance", "resource_title", "platform", "estimated_hours", "difficulty", "url"]
        ].to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Roadmap as CSV",
            data=csv_bytes,
            file_name="learning_roadmap.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with dl2:
        pdf_bytes = st.session_state.get("pdf_bytes") or generate_pdf_report(
            result,
            resume_analysis=st.session_state.get("resume_analysis"),
        )
        st.download_button(
            "📄 Download Full PDF Report",
            data=pdf_bytes,
            file_name="skill_gap_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    st.markdown(f"Showing **{len(filtered)}** recommended learning steps:")

    if filtered.empty:
        st.info("No learning resources match the selected filters.")
        return

    badge_classes = {
        "Essential": "badge-essential",
        "Important": "badge-important",
        "Recommended": "badge-recommended",
    }

    for _, row in filtered.iterrows():
        badge_cls = badge_classes.get(str(row["importance"]), "badge-important")
        st.markdown(
            f"""
            <div class="resource-card">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                    <span class="priority-badge {badge_cls}">{html.escape(str(row["importance"]))} · {html.escape(str(row["roadmap_phase"]))}</span>
                    <span style="font-size:0.82rem; color:#1D4ED8; font-weight:600;">⏱ {int(row["estimated_hours"])} hrs · {html.escape(str(row["difficulty"]))}</span>
                </div>
                <div class="resource-title">{html.escape(str(row["skill"]))} — {html.escape(str(row["resource_title"]))}</div>
                <div class="resource-meta">
                    Platform: <strong>{html.escape(str(row["platform"]))}</strong> &nbsp;|&nbsp;
                    Format: {html.escape(str(row["resource_type"]))} &nbsp;|&nbsp;
                    Category: {html.escape(str(row["category"]))}
                </div>
                <a class="resource-link-btn" href="{html.escape(str(row["url"]))}" target="_blank" rel="noopener noreferrer">
                    Open Free Resource ↗
                </a>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_explorer_page(career_df: pd.DataFrame, resources_df: pd.DataFrame) -> None:
    """Render the Career Explorer & Sample Dataset reference view."""
    _render_hero(
        "Career Explorer & Industry Dataset",
        "Browse the required skills, demand weights, and free learning catalog across all 6 tech careers.",
    )

    selected_career = st.selectbox("Inspect Career Skill Requirements", CAREER_OPTIONS)
    c_df = career_df[career_df["career"] == selected_career].copy()
    role_desc = str(c_df["role_description"].iloc[0])

    st.markdown(
        f"""
        <div class="white-card">
            <div class="card-header-title">💼 {html.escape(selected_career)}</div>
            <p style="margin:0; color:#475569;">{html.escape(role_desc)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    merged = c_df.merge(resources_df, on="skill", how="left")
    display_cols = merged[
        ["skill", "category", "importance", "demand_weight", "resource_title", "platform", "estimated_hours"]
    ].rename(
        columns={
            "skill": "Required Skill",
            "category": "Category",
            "importance": "Priority",
            "demand_weight": "Demand (1-10)",
            "resource_title": "Free Resource",
            "platform": "Platform",
            "estimated_hours": "Est. Hours",
        }
    )
    st.dataframe(display_cols, use_container_width=True, hide_index=True)

    result: SkillGapResult | None = st.session_state.get("analysis_result")
    if result is not None:
        st.markdown("#### Your Scikit-learn Cross-Career Fit Table")
        comp_display = result.career_comparison_df.rename(
            columns={
                "career": "Career Path",
                "matched_count": "Matched",
                "required_count": "Required",
                "skill_match_pct": "Exact Match (%)",
                "tfidf_similarity_pct": "TF-IDF Cosine Similarity (%)",
                "readiness_score": "Readiness Score (%)",
            }
        )
        st.dataframe(comp_display, use_container_width=True, hide_index=True)


def main() -> None:
    """Run the Streamlit application."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    _init_session_state()

    try:
        career_df, resources_df = _get_datasets()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Failed to load application datasets: {exc}")
        st.stop()

    current_page = _render_sidebar(career_df, resources_df)

    if current_page == "Student Profile & Career":
        _render_profile_page(career_df, resources_df)
    elif current_page == "Skill Gap Dashboard":
        _render_dashboard_page(career_df, resources_df)
    elif current_page == "Learning Recommendations":
        _render_recommendations_page()
    elif current_page == "Career Explorer & Dataset":
        _render_explorer_page(career_df, resources_df)


if __name__ == "__main__":
    main()
