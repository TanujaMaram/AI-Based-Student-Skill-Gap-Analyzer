"""Dataset loading, validation, and skill normalization utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CAREER_SKILLS_PATH = DATA_DIR / "career_skills.csv"
LEARNING_RESOURCES_PATH = DATA_DIR / "learning_resources.csv"

CAREER_OPTIONS: List[str] = [
    "Python Developer",
    "Java Developer",
    "Data Analyst",
    "Web Developer",
    "Full Stack Developer",
    "Machine Learning Engineer",
]

DEGREE_OPTIONS: List[str] = [
    "B.Tech / B.E.",
    "B.Sc.",
    "BCA",
    "M.Tech / M.E.",
    "M.Sc.",
    "MCA",
    "Diploma",
    "Other",
]

DEPARTMENT_OPTIONS: List[str] = [
    "Computer Science & Engineering",
    "Information Technology",
    "Artificial Intelligence & Data Science",
    "Electronics & Communication",
    "Electrical Engineering",
    "Mechanical Engineering",
    "Other",
]

IMPORTANCE_WEIGHTS: Dict[str, int] = {
    "Essential": 3,
    "Important": 2,
    "Recommended": 1,
}

# Maps common shorthand / alternate names to canonical dataset skill names.
SKILL_ALIASES: Dict[str, str] = {
    "py": "Python",
    "python3": "Python",
    "oop": "OOP & Design Patterns",
    "object oriented programming": "OOP & Design Patterns",
    "design patterns": "OOP & Design Patterns",
    "dsa": "Data Structures & Algorithms",
    "data structures": "Data Structures & Algorithms",
    "algorithms": "Data Structures & Algorithms",
    "git": "Git & GitHub",
    "github": "Git & GitHub",
    "mysql": "SQL",
    "sqlite": "SQL",
    "postgres": "PostgreSQL",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "restful apis": "REST APIs",
    "fetch api": "REST APIs & Fetch",
    "pytest": "Pytest & Unit Testing",
    "unit testing": "Pytest & Unit Testing",
    "linux": "Linux & Command Line",
    "cli": "Linux & Command Line",
    "bash": "Linux & Command Line",
    "venv": "Virtual Environments & Packaging",
    "pip": "Virtual Environments & Packaging",
    "spring": "Spring Boot",
    "hibernate": "Hibernate / JPA",
    "jpa": "Hibernate / JPA",
    "multithreading": "Multithreading & Concurrency",
    "concurrency": "Multithreading & Concurrency",
    "junit": "JUnit & Mockito",
    "mockito": "JUnit & Mockito",
    "maven": "Maven / Gradle",
    "gradle": "Maven / Gradle",
    "microservices": "Microservices Architecture",
    "excel": "Excel & Spreadsheets",
    "spreadsheets": "Excel & Spreadsheets",
    "matplotlib": "Data Visualization (Matplotlib / Seaborn)",
    "seaborn": "Data Visualization (Matplotlib / Seaborn)",
    "data visualization": "Data Visualization (Matplotlib / Seaborn)",
    "power bi": "Power BI or Tableau",
    "powerbi": "Power BI or Tableau",
    "tableau": "Power BI or Tableau",
    "statistics": "Statistics & Probability",
    "stats": "Statistics & Probability",
    "probability": "Statistics & Probability",
    "data cleaning": "Data Cleaning & Preprocessing",
    "eda": "Exploratory Data Analysis (EDA)",
    "a/b testing": "A/B Testing & Hypothesis Testing",
    "hypothesis testing": "A/B Testing & Hypothesis Testing",
    "jupyter": "Jupyter Notebooks",
    "jupyter notebook": "Jupyter Notebooks",
    "html5": "HTML",
    "css3": "CSS",
    "js": "JavaScript",
    "es6": "JavaScript",
    "ts": "TypeScript",
    "reactjs": "React",
    "react.js": "React",
    "tailwind": "Tailwind CSS",
    "devtools": "Browser DevTools & Debugging",
    "a11y": "Web Accessibility (a11y)",
    "accessibility": "Web Accessibility (a11y)",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "jest": "Jest & Frontend Testing",
    "ui/ux": "UI/UX Fundamentals",
    "node": "Node.js & Express",
    "nodejs": "Node.js & Express",
    "node.js": "Node.js & Express",
    "express": "Node.js & Express",
    "expressjs": "Node.js & Express",
    "jwt": "Authentication & Security (JWT / OAuth)",
    "oauth": "Authentication & Security (JWT / OAuth)",
    "authentication": "Authentication & Security (JWT / OAuth)",
    "testing": "Automated Testing",
    "sklearn": "Scikit-learn",
    "scikit learn": "Scikit-learn",
    "linear algebra": "Linear Algebra & Calculus",
    "calculus": "Linear Algebra & Calculus",
    "feature engineering": "Data Cleaning & Feature Engineering",
    "model evaluation": "Model Evaluation & Validation",
    "pytorch": "Deep Learning (PyTorch or TensorFlow)",
    "tensorflow": "Deep Learning (PyTorch or TensorFlow)",
    "deep learning": "Deep Learning (PyTorch or TensorFlow)",
    "mlops": "MLOps & Model Deployment (FastAPI / Docker)",
    "nlp": "Natural Language Processing (NLP)",
}

SAMPLE_PROFILES: Dict[str, Dict[str, object]] = {
    "Aarav Sharma (Aspiring ML Engineer)": {
        "name": "Aarav Sharma",
        "college": "National Institute of Technology",
        "degree": "B.Tech / B.E.",
        "department": "Computer Science & Engineering",
        "career": "Machine Learning Engineer",
        "skills": [
            "Python",
            "NumPy",
            "Pandas",
            "Data Visualization (Matplotlib / Seaborn)",
            "SQL",
            "Git & GitHub",
            "Statistics & Probability",
        ],
    },
    "Priya Nair (Aspiring Full Stack Dev)": {
        "name": "Priya Nair",
        "college": "State Engineering College",
        "degree": "B.Tech / B.E.",
        "department": "Information Technology",
        "career": "Full Stack Developer",
        "skills": [
            "HTML",
            "CSS",
            "JavaScript",
            "React",
            "Git & GitHub",
            "SQL",
        ],
    },
    "Rahul Verma (Beginner Data Analyst)": {
        "name": "Rahul Verma",
        "college": "City University",
        "degree": "B.Sc.",
        "department": "Artificial Intelligence & Data Science",
        "career": "Data Analyst",
        "skills": [
            "Excel & Spreadsheets",
            "Python",
            "SQL",
            "Jupyter Notebooks",
        ],
    },
}


def load_career_skills(path: Path = CAREER_SKILLS_PATH) -> pd.DataFrame:
    """Load and validate the industry career skills dataset."""
    if not path.exists():
        raise FileNotFoundError(f"Career skills dataset not found at: {path}")

    df = pd.read_csv(path)
    required_cols = {
        "career",
        "skill",
        "category",
        "importance",
        "demand_weight",
        "role_description",
    }
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        raise ValueError(f"Career skills dataset is missing columns: {sorted(missing_cols)}")

    df = df.copy()
    for col in ["career", "skill", "category", "importance", "role_description"]:
        df[col] = df[col].astype(str).str.strip()
    df["demand_weight"] = pd.to_numeric(df["demand_weight"], errors="raise")
    return df


def load_learning_resources(path: Path = LEARNING_RESOURCES_PATH) -> pd.DataFrame:
    """Load and validate the free learning resources dataset."""
    if not path.exists():
        raise FileNotFoundError(f"Learning resources dataset not found at: {path}")

    df = pd.read_csv(path)
    required_cols = {
        "skill",
        "resource_title",
        "platform",
        "resource_type",
        "estimated_hours",
        "difficulty",
        "url",
    }
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        raise ValueError(
            f"Learning resources dataset is missing columns: {sorted(missing_cols)}"
        )

    df = df.copy()
    for col in ["skill", "resource_title", "platform", "resource_type", "difficulty", "url"]:
        df[col] = df[col].astype(str).str.strip()
    df["estimated_hours"] = pd.to_numeric(df["estimated_hours"], errors="raise")
    return df


def get_all_catalog_skills(career_df: pd.DataFrame) -> List[str]:
    """Return sorted unique skills across all careers."""
    return sorted(career_df["skill"].unique().tolist())


def normalize_skills(raw_skills: List[str], known_skills: List[str]) -> Tuple[List[str], List[str]]:
    """
    Normalize student skills using canonical matching and common aliases.

    Returns:
        (normalized_skills, unrecognized_custom_skills)
    """
    canonical_lookup = {s.lower(): s for s in known_skills}
    normalized: List[str] = []
    unrecognized: List[str] = []
    seen = set()

    for item in raw_skills:
        cleaned = str(item).strip()
        if not cleaned:
            continue

        lowered = cleaned.lower()
        if lowered in canonical_lookup:
            canon = canonical_lookup[lowered]
        elif lowered in SKILL_ALIASES and SKILL_ALIASES[lowered].lower() in canonical_lookup:
            canon = SKILL_ALIASES[lowered]
        else:
            canon = cleaned
            if lowered not in seen:
                unrecognized.append(cleaned)

        if canon.lower() not in seen:
            seen.add(canon.lower())
            normalized.append(canon)

    return normalized, unrecognized


def parse_custom_skills(text: str) -> List[str]:
    """Parse comma- or newline-separated skill text into a clean list."""
    if not text or not text.strip():
        return []
    tokens = text.replace("\n", ",").split(",")
    return [tok.strip() for tok in tokens if tok.strip()]
