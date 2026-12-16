"""Automated tests for AI Student Skill Gap Analyzer."""

from __future__ import annotations

import pytest

from src.analyzer import StudentProfile, analyze_skill_gap
from src.charts import (
    create_career_comparison_chart,
    create_category_coverage_chart,
    create_match_donut_chart,
    create_missing_priority_chart,
    figure_to_png_bytes,
)
from src.data_loader import (
    CAREER_OPTIONS,
    get_all_catalog_skills,
    load_career_skills,
    load_learning_resources,
    normalize_skills,
    parse_custom_skills,
)
from src.pdf_report import generate_pdf_report


def test_datasets_load_and_cover_all_careers_and_resources() -> None:
    career_df = load_career_skills()
    resources_df = load_learning_resources()

    assert set(CAREER_OPTIONS).issubset(set(career_df["career"].unique()))
    career_skills = set(career_df["skill"].unique())
    resource_skills = set(resources_df["skill"].unique())

    missing_resources = career_skills - resource_skills
    assert not missing_resources, f"Skills missing learning resources: {missing_resources}"


def test_skill_normalization_and_parsing() -> None:
    career_df = load_career_skills()
    known = get_all_catalog_skills(career_df)

    parsed = parse_custom_skills("py, js, sklearn, Docker, CustomTool")
    normalized, unrecognized = normalize_skills(parsed, known)

    assert "Python" in normalized
    assert "JavaScript" in normalized
    assert "Scikit-learn" in normalized
    assert "Docker" in normalized
    assert "CustomTool" in unrecognized


def test_partial_skill_gap_analysis() -> None:
    career_df = load_career_skills()
    resources_df = load_learning_resources()

    profile = StudentProfile(
        name="Test Student",
        college="Demo College",
        degree="B.Tech / B.E.",
        department="Computer Science & Engineering",
        target_career="Python Developer",
        skills=["Python", "SQL", "Git & GitHub"],
    )
    result = analyze_skill_gap(profile, career_df, resources_df)

    assert len(result.matched_df) == 3
    assert len(result.missing_df) == len(result.required_df) - 3
    assert 0.0 < result.skill_match_score < 100.0
    assert 0.0 < result.career_readiness_score <= 100.0
    assert len(result.recommendations_df) == len(result.missing_df)
    assert result.total_estimated_hours > 0
    assert len(result.career_comparison_df) == len(CAREER_OPTIONS)


def test_full_match_returns_100_percent() -> None:
    career_df = load_career_skills()
    resources_df = load_learning_resources()

    req_skills = career_df[career_df["career"] == "Data Analyst"]["skill"].tolist()
    profile = StudentProfile(
        name="Ready Student",
        college="Demo College",
        degree="B.Sc.",
        department="Artificial Intelligence & Data Science",
        target_career="Data Analyst",
        skills=req_skills,
    )
    result = analyze_skill_gap(profile, career_df, resources_df)

    assert result.skill_match_score == 100.0
    assert result.career_readiness_score == 100.0
    assert result.missing_df.empty
    assert result.recommendations_df.empty
    assert result.total_estimated_hours == 0


def test_zero_match_and_invalid_career_handling() -> None:
    career_df = load_career_skills()
    resources_df = load_learning_resources()

    profile_zero = StudentProfile(
        name="New Learner",
        college="Demo College",
        degree="BCA",
        department="Other",
        target_career="Java Developer",
        skills=["UnknownSkillXYZ"],
    )
    res = analyze_skill_gap(profile_zero, career_df, resources_df)
    assert res.skill_match_score == 0.0
    assert len(res.missing_df) == len(res.required_df)

    bad_profile = StudentProfile(
        name="New Learner",
        college="Demo College",
        degree="BCA",
        department="Other",
        target_career="Astronaut",
        skills=["Python"],
    )
    with pytest.raises(ValueError, match="Unsupported career"):
        analyze_skill_gap(bad_profile, career_df, resources_df)


def test_charts_and_pdf_generation() -> None:
    career_df = load_career_skills()
    resources_df = load_learning_resources()
    profile = StudentProfile(
        name="Ananya Gupta",
        college="National Institute",
        degree="B.Tech / B.E.",
        department="Computer Science & Engineering",
        target_career="Machine Learning Engineer",
        skills=["Python", "Pandas", "NumPy", "SQL"],
    )
    result = analyze_skill_gap(profile, career_df, resources_df)

    figs = [
        create_match_donut_chart(result.skill_match_score, result.career_readiness_score),
        create_category_coverage_chart(result.category_summary_df),
        create_missing_priority_chart(result.missing_df),
        create_career_comparison_chart(result.career_comparison_df, profile.target_career),
    ]
    for fig in figs:
        png = figure_to_png_bytes(fig)
        assert png.startswith(b"\x89PNG")

    pdf_bytes = generate_pdf_report(result)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
