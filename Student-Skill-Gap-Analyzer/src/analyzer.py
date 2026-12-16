"""Skill gap analysis engine powered by Pandas and Scikit-learn."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.data_loader import (
    CAREER_OPTIONS,
    IMPORTANCE_WEIGHTS,
    get_all_catalog_skills,
    normalize_skills,
)


@dataclass
class StudentProfile:
    """Validated student profile input."""

    name: str
    college: str
    degree: str
    department: str
    target_career: str
    skills: List[str]


@dataclass
class SkillGapResult:
    """Complete skill gap analysis output for dashboard and PDF export."""

    profile: StudentProfile
    normalized_skills: List[str]
    unrecognized_skills: List[str]
    role_description: str
    required_df: pd.DataFrame
    matched_df: pd.DataFrame
    missing_df: pd.DataFrame
    recommendations_df: pd.DataFrame
    category_summary_df: pd.DataFrame
    career_comparison_df: pd.DataFrame
    skill_match_score: float
    weighted_match_score: float
    tfidf_similarity_score: float
    career_readiness_score: float
    readiness_level: str
    readiness_message: str
    total_estimated_hours: int


def _build_weighted_skill_document(skills_with_weights: List[tuple[str, int]]) -> str:
    """Create a token-weighted document string for TF-IDF vectorization."""
    tokens: List[str] = []
    for skill, weight in skills_with_weights:
        cleaned = skill.replace("/", " ").replace("&", " ").replace("(", " ").replace(")", " ")
        repeat = max(1, int(weight))
        tokens.extend([cleaned] * repeat)
    return " ".join(tokens)


def _compute_tfidf_similarity(
    student_skills: List[str],
    career_skills_df: pd.DataFrame,
) -> float:
    """Compute Scikit-learn TF-IDF cosine similarity (%) between student and career skills."""
    if not student_skills or career_skills_df.empty:
        return 0.0

    career_pairs = [
        (row["skill"], IMPORTANCE_WEIGHTS.get(row["importance"], 1))
        for _, row in career_skills_df.iterrows()
    ]
    student_pairs = [(skill, 2) for skill in student_skills]

    career_doc = _build_weighted_skill_document(career_pairs)
    student_doc = _build_weighted_skill_document(student_pairs)

    if not career_doc.strip() or not student_doc.strip():
        return 0.0

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
    tfidf_matrix = vectorizer.fit_transform([career_doc, student_doc])
    similarity = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
    return round(max(0.0, min(100.0, similarity * 100.0)), 1)


def _classify_readiness(score: float) -> tuple[str, str]:
    """Return human-friendly readiness tier and coaching summary."""
    if score >= 85.0:
        return (
            "Job Ready",
            "Strong match! Focus on polishing portfolio projects and mock interviews.",
        )
    if score >= 65.0:
        return (
            "Interview Ready",
            "Great foundation! Closing a few remaining gaps will make you highly competitive.",
        )
    if score >= 40.0:
        return (
            "Developing Foundation",
            "Solid start! Prioritize the Essential missing skills in your roadmap next.",
        )
    return (
        "Getting Started",
        "Early stage — follow Phase 1 of your learning roadmap to build core fundamentals.",
    )


def analyze_skill_gap(
    profile: StudentProfile,
    career_df: pd.DataFrame,
    resources_df: pd.DataFrame,
) -> SkillGapResult:
    """Run full skill gap analysis, Scikit-learn similarity scoring, and recommendations."""
    if profile.target_career not in CAREER_OPTIONS:
        raise ValueError(f"Unsupported career selected: {profile.target_career}")

    all_skills = get_all_catalog_skills(career_df)
    normalized_skills, unrecognized_skills = normalize_skills(profile.skills, all_skills)
    student_skill_set = {s.lower() for s in normalized_skills}

    # Filter career dataset for the selected career
    required_df = career_df[career_df["career"] == profile.target_career].copy()
    if required_df.empty:
        raise ValueError(f"No skills found for career: {profile.target_career}")

    role_description = str(required_df["role_description"].iloc[0])
    required_df["importance_rank"] = (
        required_df["importance"].map(IMPORTANCE_WEIGHTS).fillna(1).astype(int)
    )
    required_df["is_matched"] = required_df["skill"].str.lower().isin(student_skill_set)

    matched_df = (
        required_df[required_df["is_matched"]]
        .sort_values(by=["importance_rank", "demand_weight", "skill"], ascending=[False, False, True])
        .reset_index(drop=True)
    )
    missing_df = (
        required_df[~required_df["is_matched"]]
        .sort_values(by=["importance_rank", "demand_weight", "skill"], ascending=[False, False, True])
        .reset_index(drop=True)
    )

    total_required = len(required_df)
    matched_count = len(matched_df)

    skill_match_score = round((matched_count / total_required) * 100.0, 1) if total_required else 0.0

    total_weight = float(required_df["demand_weight"].sum())
    matched_weight = float(matched_df["demand_weight"].sum())
    weighted_match_score = (
        round((matched_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
    )

    tfidf_similarity_score = _compute_tfidf_similarity(normalized_skills, required_df)

    if matched_count == total_required and total_required > 0:
        career_readiness_score = 100.0
    elif not normalized_skills:
        career_readiness_score = 0.0
    else:
        career_readiness_score = round(
            min(100.0, 0.70 * weighted_match_score + 0.30 * tfidf_similarity_score),
            1,
        )

    readiness_level, readiness_message = _classify_readiness(career_readiness_score)

    # Category summary via Pandas groupby
    category_summary_df = (
        required_df.groupby("category", as_index=False)
        .agg(
            required_skills=("skill", "count"),
            matched_skills=("is_matched", "sum"),
        )
        .sort_values(by=["required_skills", "category"], ascending=[False, True])
        .reset_index(drop=True)
    )
    category_summary_df["matched_skills"] = category_summary_df["matched_skills"].astype(int)
    category_summary_df["missing_skills"] = (
        category_summary_df["required_skills"] - category_summary_df["matched_skills"]
    )
    category_summary_df["coverage_pct"] = (
        (category_summary_df["matched_skills"] / category_summary_df["required_skills"]) * 100.0
    ).round(1)

    # Merge missing skills with learning resources
    if not missing_df.empty:
        recommendations_df = missing_df.merge(resources_df, on="skill", how="left")
        recommendations_df["resource_title"] = recommendations_df["resource_title"].fillna(
            "Official Documentation & Hands-on Practice"
        )
        recommendations_df["platform"] = recommendations_df["platform"].fillna("Community Docs")
        recommendations_df["resource_type"] = recommendations_df["resource_type"].fillna("Guide")
        recommendations_df["estimated_hours"] = (
            recommendations_df["estimated_hours"].fillna(10).astype(int)
        )
        recommendations_df["difficulty"] = recommendations_df["difficulty"].fillna("Beginner")
        recommendations_df["url"] = recommendations_df["url"].fillna(
            "https://roadmap.sh/"
        )
        phase_map: Dict[str, str] = {
            "Essential": "Phase 1: Core Essentials",
            "Important": "Phase 2: Industry Stack",
            "Recommended": "Phase 3: Career Boosters",
        }
        recommendations_df["roadmap_phase"] = (
            recommendations_df["importance"].map(phase_map).fillna("Phase 2: Industry Stack")
        )
        total_estimated_hours = int(recommendations_df["estimated_hours"].sum())
    else:
        recommendations_df = pd.DataFrame(
            columns=[
                "career",
                "skill",
                "category",
                "importance",
                "demand_weight",
                "resource_title",
                "platform",
                "resource_type",
                "estimated_hours",
                "difficulty",
                "url",
                "roadmap_phase",
            ]
        )
        total_estimated_hours = 0

    # Cross-career comparison across all 6 careers
    comparison_rows = []
    for career_name in CAREER_OPTIONS:
        c_df = career_df[career_df["career"] == career_name]
        c_total = len(c_df)
        c_matched = int(c_df["skill"].str.lower().isin(student_skill_set).sum())
        c_match_pct = round((c_matched / c_total) * 100.0, 1) if c_total else 0.0
        c_total_w = float(c_df["demand_weight"].sum())
        c_matched_w = float(
            c_df[c_df["skill"].str.lower().isin(student_skill_set)]["demand_weight"].sum()
        )
        c_weighted = round((c_matched_w / c_total_w) * 100.0, 1) if c_total_w else 0.0
        c_tfidf = _compute_tfidf_similarity(normalized_skills, c_df)
        c_readiness = (
            100.0
            if (c_matched == c_total and c_total > 0)
            else (0.0 if not normalized_skills else round(min(100.0, 0.70 * c_weighted + 0.30 * c_tfidf), 1))
        )
        comparison_rows.append(
            {
                "career": career_name,
                "matched_count": c_matched,
                "required_count": c_total,
                "skill_match_pct": c_match_pct,
                "tfidf_similarity_pct": c_tfidf,
                "readiness_score": c_readiness,
            }
        )

    career_comparison_df = (
        pd.DataFrame(comparison_rows)
        .sort_values(by=["readiness_score", "skill_match_pct"], ascending=[False, False])
        .reset_index(drop=True)
    )

    return SkillGapResult(
        profile=profile,
        normalized_skills=normalized_skills,
        unrecognized_skills=unrecognized_skills,
        role_description=role_description,
        required_df=required_df,
        matched_df=matched_df,
        missing_df=missing_df,
        recommendations_df=recommendations_df,
        category_summary_df=category_summary_df,
        career_comparison_df=career_comparison_df,
        skill_match_score=skill_match_score,
        weighted_match_score=weighted_match_score,
        tfidf_similarity_score=tfidf_similarity_score,
        career_readiness_score=career_readiness_score,
        readiness_level=readiness_level,
        readiness_message=readiness_message,
        total_estimated_hours=total_estimated_hours,
    )
