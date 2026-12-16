"""Tests for the AI Resume Analyzer module (PyMuPDF extraction & edge cases)."""

from __future__ import annotations

from io import BytesIO

import pymupdf
import pytest
from PIL import Image

from src.analyzer import StudentProfile, analyze_skill_gap
from src.data_loader import get_all_catalog_skills, load_career_skills, load_learning_resources
from src.pdf_report import generate_pdf_report
from src.resume_analyzer import (
    ResumeExtractionError,
    ScannedPDFError,
    analyze_resume_pdf,
    extract_text_from_pdf,
)


def _create_text_pdf_bytes(lines: list[str]) -> bytes:
    """Create an in-memory text-based PDF using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page()
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 18
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _create_scanned_image_pdf_bytes() -> bytes:
    """Create an image-only PDF with zero selectable text to simulate a scanned resume."""
    img = Image.new("RGB", (400, 500), color=(255, 255, 255))
    img_buf = BytesIO()
    img.save(img_buf, format="PNG")

    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(pymupdf.Rect(20, 20, 380, 480), stream=img_buf.getvalue())
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_resume_extracts_all_requested_skills_education_and_experience() -> None:
    career_df = load_career_skills()
    resources_df = load_learning_resources()
    known_skills = get_all_catalog_skills(career_df)

    resume_lines = [
        "Rohan Kulkarni",
        "rohan.kulkarni@example.com | +91-9876543210",
        "Education",
        "B.Tech in Computer Science & Engineering, National Institute of Technology (2022 - 2026)",
        "CGPA: 8.7 / 10",
        "Technical Skills",
        "Languages & Web: Python, Java, SQL, HTML, CSS, JavaScript, React",
        "AI & Analytics: Machine Learning, Data Science, Excel, Power BI",
        "Experience",
        "Data Science Intern at BrightAnalytics (May 2025 - Aug 2025)",
        "Built predictive churn models using Python, SQL, and Power BI dashboards.",
    ]
    pdf_bytes = _create_text_pdf_bytes(resume_lines)

    analysis = analyze_resume_pdf(pdf_bytes, "rohan_resume.pdf", known_skills)

    assert analysis.filename == "rohan_resume.pdf"
    assert analysis.page_count == 1
    assert analysis.candidate_name == "Rohan Kulkarni"
    assert analysis.detected_degree == "B.Tech / B.E."
    assert analysis.detected_department == "Computer Science & Engineering"
    assert analysis.detected_college == "National Institute of Technology"
    assert analysis.graduation_year == "2026"
    assert len(analysis.education_lines) >= 1
    assert len(analysis.experience_lines) >= 1

    expected_skills = {
        "Python",
        "Java",
        "SQL",
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Excel & Spreadsheets",
        "Power BI or Tableau",
        "Machine Learning",
        "Data Science",
    }
    assert expected_skills.issubset(set(analysis.extracted_skills))

    # Feed extracted skills into skill gap analyzer and PDF report generator
    profile = StudentProfile(
        name=analysis.candidate_name or "Student",
        college=analysis.detected_college or "University",
        degree=analysis.detected_degree or "B.Tech / B.E.",
        department=analysis.detected_department or "Computer Science & Engineering",
        target_career="Data Analyst",
        skills=analysis.extracted_skills,
    )
    result = analyze_skill_gap(profile, career_df, resources_df)
    assert "Python" in result.matched_df["skill"].tolist()
    assert "SQL" in result.matched_df["skill"].tolist()
    assert "Excel & Spreadsheets" in result.matched_df["skill"].tolist()
    assert "Power BI or Tableau" in result.matched_df["skill"].tolist()
    assert result.skill_match_score > 0.0
    assert len(result.recommendations_df) == len(result.missing_df)

    report_bytes = generate_pdf_report(result, resume_analysis=analysis)
    assert report_bytes.startswith(b"%PDF")
    assert len(report_bytes) > 5000


def test_scanned_pdf_raises_friendly_error() -> None:
    scanned_bytes = _create_scanned_image_pdf_bytes()
    with pytest.raises(ScannedPDFError, match="scanned"):
        extract_text_from_pdf(scanned_bytes)


def test_invalid_empty_and_encrypted_pdf_handling() -> None:
    with pytest.raises(ResumeExtractionError, match="empty"):
        extract_text_from_pdf(b"")

    with pytest.raises(ResumeExtractionError, match="corrupted|valid|open"):
        extract_text_from_pdf(b"This is definitely not a PDF file")

    # Encrypted PDF
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Protected Resume Python SQL")
    encrypted_bytes = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner123",
        user_pw="user123",
    )
    doc.close()

    with pytest.raises(ResumeExtractionError, match="password-protected"):
        extract_text_from_pdf(encrypted_bytes)


@pytest.mark.parametrize(
    ("resume_lines", "expected_college", "expected_degree", "expected_dept", "expected_year"),
    [
        (
            [
                "Sneha Deshmukh",
                "EDUCATION",
                "University of Mumbai, Mumbai",
                "Bachelor of Science in Information Technology | Class of 2025",
                "Skills: Python, SQL, Excel, Power BI",
            ],
            "University of Mumbai",
            "B.Sc.",
            "Information Technology",
            "2025",
        ),
        (
            [
                "Karthik Subramanian",
                "Academic Background",
                "College: PSG College of Technology",
                "Degree: B.Tech in Artificial Intelligence & Data Science (2022 - 2026)",
                "Technical Skills: Python, Machine Learning, Data Science, Pandas",
            ],
            "PSG College of Technology",
            "B.Tech / B.E.",
            "Artificial Intelligence & Data Science",
            "2026",
        ),
        (
            [
                "Aditi Rao",
                "Education: B.E. Electronics & Communication | IIT Bombay | 2021 - 2025",
                "Skills: Java, SQL, Git, Docker",
            ],
            "IIT Bombay",
            "B.Tech / B.E.",
            "Electronics & Communication",
            "2025",
        ),
        (
            [
                "Vikram Menon",
                "Educational Qualifications",
                "MCA - Vellore Institute of Technology (Expected 2027)",
                "Skills: HTML, CSS, JavaScript, React",
            ],
            "Vellore Institute of Technology",
            "MCA",
            None,
            "2027",
        ),
        (
            [
                "Demo Candidate",
                "Technical Skills: Python, SQL, HTML, CSS",
                "Experience: Freelance Web Developer (2024)",
            ],
            None,
            None,
            None,
            None,
        ),
        (
            [
                "Arjun Nair",
                "1. EDUCATION",
                "B.Tech in Computer Science & Engineering",
                "Cochin University of Science and Technology (2021 - 2025)",
                "Skills: Python, Django, SQL",
            ],
            "Cochin University of Science and Technology",
            "B.Tech / B.E.",
            "Computer Science & Engineering",
            "2025",
        ),
        (
            [
                "Neha Joshi",
                "E D U C A T I O N",
                "B.Tech Computer Science Vellore Institute of Technology",
                "Batch: 2026",
                "Skills: Java, Spring Boot, SQL",
            ],
            "Vellore Institute of Technology",
            "B.Tech / B.E.",
            "Computer Science & Engineering",
            "2026",
        ),
        (
            [
                "Siddharth Patil",
                "Education Details",
                "12th Standard, St. Mary's High School (2022)",
                "B.E. Mechanical Engineering, Dr. D. Y. Patil Institute of Technology (2022 - 2026)",
                "Skills: Python, Git",
            ],
            "Dr. D. Y. Patil Institute of Technology",
            "B.Tech / B.E.",
            "Mechanical Engineering",
            "2026",
        ),
        (
            [
                "Pooja Deshpande",
                "Academic Credentials",
                "B.Tech Information Technology, MIT School of Engineering (2025)",
                "Skills: HTML, CSS, JavaScript",
            ],
            "MIT School of Engineering",
            "B.Tech / B.E.",
            "Information Technology",
            "2025",
        ),
    ],
)
def test_multiple_sample_resume_formats_education_and_college(
    resume_lines: list[str],
    expected_college: str | None,
    expected_degree: str | None,
    expected_dept: str | None,
    expected_year: str | None,
) -> None:
    known_skills = get_all_catalog_skills(load_career_skills())
    pdf_bytes = _create_text_pdf_bytes(resume_lines)
    analysis = analyze_resume_pdf(pdf_bytes, "sample_resume.pdf", known_skills)

    assert analysis.detected_college == expected_college
    assert analysis.detected_college != "Extracted from Resume"
    assert analysis.detected_degree == expected_degree
    assert analysis.detected_department == expected_dept
    assert analysis.graduation_year == expected_year
