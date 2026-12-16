"""AI Resume Analyzer powered by PyMuPDF for PDF text, skill, education, and experience extraction."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import pymupdf

from src.data_loader import DEGREE_OPTIONS, DEPARTMENT_OPTIONS, SKILL_ALIASES


class ResumeExtractionError(ValueError):
    """Raised when a PDF resume cannot be parsed."""


class ScannedPDFError(ResumeExtractionError):
    """Raised when a PDF appears to be scanned/image-only with no extractable text."""


@dataclass
class ResumeAnalysis:
    """Structured information extracted from an uploaded PDF resume."""

    filename: str
    page_count: int
    raw_text: str
    candidate_name: Optional[str] = None
    detected_college: Optional[str] = None
    detected_degree: Optional[str] = None
    detected_department: Optional[str] = None
    graduation_year: Optional[str] = None
    extracted_skills: List[str] = field(default_factory=list)
    catalog_skills: List[str] = field(default_factory=list)
    domain_skills: List[str] = field(default_factory=list)
    education_lines: List[str] = field(default_factory=list)
    experience_lines: List[str] = field(default_factory=list)


# Additional broad domain skills and multi-word patterns to recognize in resumes
RESUME_EXTRA_SKILL_PATTERNS: Dict[str, List[str]] = {
    "Machine Learning": [r"\bmachine\s+learning\b", r"\bml\s+models?\b"],
    "Data Science": [r"\bdata\s+science\b"],
}

# Specific regex patterns for catalog skills whose canonical names contain slashes,
# parentheses, or short symbols that benefit from flexible resume matching.
CATALOG_SKILL_PATTERNS: Dict[str, List[str]] = {
    "Python": [r"\bpython\b", r"\bpython3\b"],
    "Java": [r"\bjava\b(?!\s*script)"],
    "SQL": [r"\bsql\b", r"\bmysql\b", r"\bsqlite\b", r"\bt-sql\b", r"\bpl/sql\b"],
    "HTML": [r"\bhtml5?\b"],
    "CSS": [r"\bcss3?\b"],
    "JavaScript": [r"\bjavascript\b", r"\bjava\s+script\b", r"\bjs\b", r"\becmascript\b", r"\bes6\b"],
    "TypeScript": [r"\btypescript\b"],
    "React": [r"\breact(?:\.js|js)?\b"],
    "Next.js": [r"\bnext(?:\.js|js)\b"],
    "Node.js & Express": [r"\bnode(?:\.js|js)\b", r"\bexpress(?:\.js|js)?\b"],
    "Tailwind CSS": [r"\btailwind(?:\s+css)?\b"],
    "Excel & Spreadsheets": [r"\b(?:ms\s+|microsoft\s+)?excel\b", r"\bspreadsheets?\b"],
    "Power BI or Tableau": [r"\bpower\s*bi\b", r"\btableau\b"],
    "Pandas": [r"\bpandas\b"],
    "NumPy": [r"\bnumpy\b"],
    "Scikit-learn": [r"\bscikit[\s-]?learn\b", r"\bsklearn\b"],
    "Data Visualization (Matplotlib / Seaborn)": [
        r"\bmatplotlib\b",
        r"\bseaborn\b",
        r"\bdata\s+visualization\b",
    ],
    "Deep Learning (PyTorch or TensorFlow)": [
        r"\bdeep\s+learning\b",
        r"\bpytorch\b",
        r"\btensorflow\b",
        r"\bkeras\b",
    ],
    "Natural Language Processing (NLP)": [
        r"\bnatural\s+language\s+processing\b",
        r"\bnlp\b",
    ],
    "Statistics & Probability": [r"\bstatistics\b", r"\bprobability\b"],
    "Linear Algebra & Calculus": [r"\blinear\s+algebra\b", r"\bcalculus\b"],
    "Data Cleaning & Preprocessing": [
        r"\bdata\s+cleaning\b",
        r"\bdata\s+preprocessing\b",
    ],
    "Data Cleaning & Feature Engineering": [r"\bfeature\s+engineering\b"],
    "Exploratory Data Analysis (EDA)": [
        r"\bexploratory\s+data\s+analysis\b",
        r"\beda\b",
    ],
    "A/B Testing & Hypothesis Testing": [
        r"\ba/b\s+testing\b",
        r"\bhypothesis\s+testing\b",
    ],
    "Model Evaluation & Validation": [
        r"\bmodel\s+evaluation\b",
        r"\bcross[\s-]?validation\b",
    ],
    "MLOps & Model Deployment (FastAPI / Docker)": [
        r"\bmlops\b",
        r"\bmodel\s+deployment\b",
    ],
    "Git & GitHub": [r"\bgit\b", r"\bgithub\b"],
    "Docker": [r"\bdocker\b"],
    "PostgreSQL": [r"\bpostgresql\b", r"\bpostgres\b"],
    "MongoDB": [r"\bmongodb\b"],
    "Django": [r"\bdjango\b"],
    "FastAPI": [r"\bfastapi\b"],
    "Flask": [r"\bflask\b"],
    "Spring Boot": [r"\bspring\s*boot\b"],
    "Hibernate / JPA": [r"\bhibernate\b", r"\bjpa\b"],
    "REST APIs": [r"\brest(?:ful)?\s+apis?\b"],
    "REST APIs & Fetch": [r"\bfetch\s+api\b"],
    "Data Structures & Algorithms": [
        r"\bdata\s+structures\b",
        r"\balgorithms\b",
        r"\bdsa\b",
    ],
    "OOP & Design Patterns": [
        r"\boop\b",
        r"\bobject[\s-]+oriented\b",
        r"\bdesign\s+patterns\b",
    ],
    "Pytest & Unit Testing": [r"\bpytest\b", r"\bunit\s+testing\b"],
    "JUnit & Mockito": [r"\bjunit\b", r"\bmockito\b"],
    "Jest & Frontend Testing": [r"\bjest\b", r"\breact\s+testing\s+library\b"],
    "Automated Testing": [r"\bautomated\s+testing\b", r"\bselenium\b", r"\bcypress\b"],
    "Maven / Gradle": [r"\bmaven\b", r"\bgradle\b"],
    "Microservices Architecture": [r"\bmicroservices\b"],
    "Multithreading & Concurrency": [r"\bmultithreading\b", r"\bconcurrency\b"],
    "Linux & Command Line": [r"\blinux\b", r"\bbash\b", r"\bcommand\s+line\b"],
    "Virtual Environments & Packaging": [r"\bvirtual\s+environments?\b", r"\bvenv\b"],
    "Jupyter Notebooks": [r"\bjupyter\b"],
    "Responsive Web Design": [r"\bresponsive\s+(?:web\s+)?design\b"],
    "Browser DevTools & Debugging": [r"\bdevtools\b", r"\bchrome\s+devtools\b"],
    "Web Accessibility (a11y)": [r"\baccessibility\b", r"\ba11y\b", r"\bwcag\b"],
    "UI/UX Fundamentals": [r"\bui/ux\b", r"\bfigma\b", r"\buser\s+experience\b"],
    "Authentication & Security (JWT / OAuth)": [r"\bjwt\b", r"\boauth\b"],
    "Cloud Deployment Basics": [
        r"\baws\b",
        r"\bazure\b",
        r"\bgcp\b",
        r"\bcloud\s+deployment\b",
        r"\bvercel\b",
        r"\bnetlify\b",
    ],
}

DEGREE_MATCHERS: List[Tuple[str, str]] = [
    (r"\b(?:b\.?\s*tech|bachelor\s+of\s+technology|b\.?\s*e\.?|bachelor\s+of\s+engineering)\b", "B.Tech / B.E."),
    (r"\b(?:m\.?\s*tech|master\s+of\s+technology|m\.?\s*e\.?|master\s+of\s+engineering)\b", "M.Tech / M.E."),
    (r"\b(?:bca|bachelor\s+of\s+computer\s+applications)\b", "BCA"),
    (r"\b(?:mca|master\s+of\s+computer\s+applications)\b", "MCA"),
    (r"\b(?:b\.?\s*sc|bachelor\s+of\s+science)\b", "B.Sc."),
    (r"\b(?:m\.?\s*sc|master\s+of\s+science)\b", "M.Sc."),
    (r"\bdiploma\b", "Diploma"),
]

DEPARTMENT_MATCHERS: List[Tuple[str, str]] = [
    (r"\b(?:computer\s+science|cse)\b", "Computer Science & Engineering"),
    (r"\binformation\s+technology\b", "Information Technology"),
    (r"\b(?:artificial\s+intelligence|data\s+science|ai\s*&\s*ds|aiml)\b", "Artificial Intelligence & Data Science"),
    (r"\b(?:electronics|ece)\b", "Electronics & Communication"),
    (r"\belectrical\b", "Electrical Engineering"),
    (r"\bmechanical\b", "Mechanical Engineering"),
]

SECTION_STOP_WORDS = {
    "skills",
    "technical skills",
    "core competencies",
    "summary",
    "objective",
    "profile",
    "education",
    "educational background",
    "educational qualifications",
    "academic background",
    "academic details",
    "academics",
    "experience",
    "work experience",
    "professional experience",
    "internship",
    "internships",
    "projects",
    "academic projects",
    "certifications",
    "achievements",
    "awards",
    "publications",
    "languages",
    "interests",
    "hobbies",
    "references",
}


def extract_text_from_pdf(pdf_bytes: bytes) -> Tuple[str, int]:
    """
    Extract plain text from PDF bytes using PyMuPDF.

    Raises:
        ResumeExtractionError: If the file is empty, invalid, or encrypted.
        ScannedPDFError: If the PDF contains no selectable text (likely scanned).
    """
    if not pdf_bytes:
        raise ResumeExtractionError("The uploaded file is empty. Please upload a valid PDF resume.")

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:  # noqa: BLE001
        raise ResumeExtractionError(
            "Unable to open this file as a PDF. Please verify the file is not corrupted."
        ) from exc

    try:
        if doc.needs_pass:
            raise ResumeExtractionError(
                "This PDF is password-protected. Please upload an unlocked PDF resume."
            )

        page_count = doc.page_count
        if page_count == 0:
            raise ResumeExtractionError("The uploaded PDF contains zero pages.")

        pages_text: List[str] = []
        has_images = False
        for page in doc:
            text = page.get_text("text") or ""
            pages_text.append(text)
            if page.get_images(full=False):
                has_images = True

        combined_text = "\n".join(pages_text).strip()
        alnum_chars = sum(1 for ch in combined_text if ch.isalnum())

        if alnum_chars < 25:
            if has_images:
                raise ScannedPDFError(
                    "No selectable text was found in this PDF — it looks like a scanned or image-based PDF. "
                    "Please upload a text-based PDF resume or enter your skills manually."
                )
            raise ScannedPDFError(
                "Could not find readable text in this PDF. Please upload a text-based PDF resume."
            )

        return combined_text, page_count
    finally:
        doc.close()


def _extract_skills_from_text(text: str, known_catalog_skills: List[str]) -> Tuple[List[str], List[str]]:
    """Identify canonical catalog skills and broad domain skills from resume text."""
    catalog_lookup = {s.lower(): s for s in known_catalog_skills}
    found_catalog: List[str] = []
    seen_catalog = set()

    # 1. Regex patterns for catalog skills
    for skill_name, patterns in CATALOG_SKILL_PATTERNS.items():
        if skill_name.lower() not in catalog_lookup:
            continue
        for pat in patterns:
            if re.search(pat, text, flags=re.IGNORECASE):
                canon = catalog_lookup[skill_name.lower()]
                if canon.lower() not in seen_catalog:
                    seen_catalog.add(canon.lower())
                    found_catalog.append(canon)
                break

    # 2. Check any remaining catalog skills and aliases with safe word boundaries
    for skill in known_catalog_skills:
        if skill.lower() in seen_catalog:
            continue
        escaped = re.escape(skill)
        if re.search(rf"(?<!\w){escaped}(?!\w)", text, flags=re.IGNORECASE):
            seen_catalog.add(skill.lower())
            found_catalog.append(skill)

    for alias, target in SKILL_ALIASES.items():
        if target.lower() in catalog_lookup and target.lower() not in seen_catalog:
            escaped = re.escape(alias)
            if re.search(rf"(?<!\w){escaped}(?!\w)", text, flags=re.IGNORECASE):
                seen_catalog.add(target.lower())
                found_catalog.append(catalog_lookup[target.lower()])

    # 3. Broad domain skills (e.g., Machine Learning, Data Science)
    found_domain: List[str] = []
    for domain_skill, patterns in RESUME_EXTRA_SKILL_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, text, flags=re.IGNORECASE):
                found_domain.append(domain_skill)
                break

    return found_catalog, found_domain


def _normalize_header_text(line: str) -> str:
    """Normalize section headers including spaced-out uppercase letters like 'E D U C A T I O N'."""
    stripped = re.sub(r"^\s*(?:\d+[.)]\s*)?", "", line).strip()
    stripped = re.sub(r"[:\-–|]+$", "", stripped).strip()
    # Collapse single-letter spaced headers e.g. "E D U C A T I O N" -> "EDUCATION"
    if re.fullmatch(r"(?:[A-Za-z]\s+){3,}[A-Za-z]", stripped):
        stripped = stripped.replace(" ", "")
    return stripped.lower()


def _extract_section_lines(lines: List[str], header_keywords: Tuple[str, ...], max_lines: int = 12) -> List[str]:
    """Extract clean lines belonging to a resume section header (supports inline and spaced headers)."""
    captured: List[str] = []
    in_section = False
    sorted_keywords = sorted(header_keywords, key=len, reverse=True)

    for raw_line in lines:
        line = re.sub(r"\s+", " ", raw_line).strip(" \t•|-*")
        if not line:
            continue

        # Handle inline headers like "Education: B.Tech in CSE, Anna University"
        inline_match = re.match(
            r"^(?:\d+[.)]\s*)?(" + "|".join(re.escape(k) for k in sorted_keywords) + r")\s*[:\-–|]\s*(.+)$",
            line,
            flags=re.IGNORECASE,
        )
        if inline_match:
            in_section = True
            rest = inline_match.group(2).strip()
            if rest:
                captured.append(rest)
                if len(captured) >= max_lines:
                    break
            continue

        normalized_header = _normalize_header_text(line)
        if any(
            normalized_header == kw or normalized_header.startswith(f"{kw} ")
            for kw in sorted_keywords
        ) and len(line) <= 55:
            in_section = True
            continue

        if in_section:
            if normalized_header in SECTION_STOP_WORDS and len(line) <= 45:
                break
            captured.append(line)
            if len(captured) >= max_lines:
                break

    return captured


def _extract_candidate_name(lines: List[str]) -> Optional[str]:
    """Heuristically extract the candidate's name from the top lines of a resume."""
    skip_words = {"resume", "curriculum", "vitae", "cv", "profile", "summary", "email", "phone"}
    for raw_line in lines[:6]:
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line or "@" in line or "http" in line or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 < len(words) <= 4 and not any(w.lower() in skip_words for w in words):
            if all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
                return line
    return None


def _clean_college_candidate(candidate: str) -> Optional[str]:
    """Clean and validate an extracted college/university candidate string."""
    cleaned = re.sub(r"\s+", " ", candidate).strip(" \t,.;:|•-*()")
    # Strip common leading prepositions or degree noise
    cleaned = re.sub(r"^(?:from|at|in|of|by)\s+", "", cleaned, flags=re.IGNORECASE).strip(" ,.-")
    # Remove trailing year/CGPA/parenthetical notes
    cleaned = re.split(
        r"\s*(?:\(|\[|\||—|–|\bCGPA\b|\bGPA\b|\b20\d{2}\b|\b19\d{2}\b)",
        cleaned,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip(" ,.-:")

    if len(cleaned) < 3:
        return None

    lowered = cleaned.lower()
    invalid_exact = {
        "college",
        "university",
        "institute",
        "institution",
        "school",
        "academy",
        "education",
        "extracted from resume",
        "not specified",
    }
    if lowered in invalid_exact:
        return None
    first_word = lowered.split()[0]
    if first_word in {"my", "this", "that", "your", "our", "his", "her", "their", "a", "an", "some", "any", "attended", "local"}:
        return None
    if any(bad in lowered for bad in ("school of thought", "college football", "university project")):
        return None

    return cleaned


def _strip_leading_degree_or_dept(segment: str) -> str:
    """Remove leading degree/department prefixes when packed onto the same line without delimiters."""
    cleaned = segment.strip()
    degree_prefix = (
        r"^(?:B\.?\s*Tech|B\.?\s*E\.?|B\.?\s*Sc\.?|BCA|M\.?\s*Tech|M\.?\s*E\.?|M\.?\s*Sc\.?|MCA|Ph\.?\s*D\.?|Diploma|"
        r"Bachelor(?:\s+of\s+(?:Technology|Engineering|Science|Computer\s+Applications|Arts))?|"
        r"Master(?:\s+of\s+(?:Technology|Engineering|Science|Computer\s+Applications|Arts))?)"
        r"(?:\s+(?:in|of))?\s+"
    )
    cleaned = re.sub(degree_prefix, "", cleaned, flags=re.IGNORECASE).strip()
    dept_prefix = (
        r"^(?:Computer\s+Science(?:\s*(?:&|and)\s*Engineering)?|"
        r"Information\s+Technology|"
        r"Artificial\s+Intelligence(?:\s*(?:&|and)\s*(?:Data\s+Science|Machine\s+Learning))?|"
        r"Data\s+Science|"
        r"Electronics(?:\s*(?:&|and)\s*Communication(?:\s+Engineering)?)?|"
        r"Electrical(?:\s+Engineering)?|"
        r"Mechanical(?:\s+Engineering)?|"
        r"Civil(?:\s+Engineering)?|"
        r"CSE|ECE|IT|AIML)\b[\s,:\-–]*"
    )
    cleaned = re.sub(dept_prefix, "", cleaned, flags=re.IGNORECASE).strip()
    return cleaned


def _match_institution_in_segment(segment: str, allow_acronyms: bool = False) -> Optional[str]:
    """Match a college/university name inside a single resume line or segment."""
    # 1. Explicit label e.g. "College: ABC Engineering College" or "College / University: Anna University"
    label_match = re.match(
        r"^(?:college\s*/\s*university|university\s*/\s*college|college|university|institution|institute|school)\s*(?:name)?\s*[:\-–]\s*(.+)$",
        segment.strip(),
        flags=re.IGNORECASE,
    )
    if label_match:
        cleaned = _clean_college_candidate(label_match.group(1))
        if cleaned:
            return cleaned

    segment = _strip_leading_degree_or_dept(segment)
    if not segment:
        return None

    inst_suffix_tail = (
        r"(?:\s+(?:of|for|in|and|&|the|to|be)\s+"
        r"(?:[A-Za-z0-9&.'\-]+(?:\s+(?:[A-Za-z0-9&.'\-]+|of|for|in|and|&|the)){0,5}))?"
    )
    inst_keywords = (
        r"(?:Deemed\s+to\s+be\s+University|"
        r"[Uu]niversity" + inst_suffix_tail + r"|"
        r"UNIVERSITY" + inst_suffix_tail + r"|"
        r"[Ii]nstitute" + inst_suffix_tail + r"|"
        r"INSTITUTE" + inst_suffix_tail + r"|"
        r"[Cc]ollege" + inst_suffix_tail + r"|"
        r"COLLEGE" + inst_suffix_tail + r"|"
        r"[Ss]chool" + inst_suffix_tail + r"|"
        r"[Pp]olytechnic|POLYTECHNIC|"
        r"[Aa]cademy" + inst_suffix_tail + r"|"
        r"[Vv]ishwavidyalaya|[Mm]ahavidyalaya|[Vv]idyalaya|[Vv]idyapeetham|[Vv]idyapeeth)"
    )

    # 2. Compound / suffix institution names (e.g. "Shri Vishnu Engineering college for women", "National Institute of Technology")
    suffix_pattern = re.compile(
        r"\b([A-Z][A-Za-z0-9&.'\-]*(?:\s+(?:[A-Za-z][A-Za-z0-9&.'\-]*|of|and|for|&|the)){0,10}\s+"
        + inst_keywords
        + r"(?:\s+(?:[A-Z][A-Za-z0-9&.'\-]+)){0,2})\b"
    )
    m = suffix_pattern.search(segment)
    if m:
        cleaned = _clean_college_candidate(m.group(1))
        if cleaned:
            return cleaned

    # 3. Prefix institution names (e.g. "University of Mumbai", "University of Texas at Austin")
    prefix_pattern = re.compile(
        r"\b((?:University|College|Institute|School|Academy|UNIVERSITY|COLLEGE|INSTITUTE)\s+(?:of|OF)\s+"
        r"[A-Z][A-Za-z0-9&.'\-]*(?:\s+(?:[A-Z][A-Za-z0-9&.'\-]*|of|and|for|at|the|&|OF|AND|AT)){0,5})\b"
    )
    m = prefix_pattern.search(segment)
    if m:
        cleaned = _clean_college_candidate(m.group(1))
        if cleaned:
            return cleaned

    # 4. Well-known college acronyms (only inside verified Education lines)
    if allow_acronyms:
        acronym_pattern = re.compile(
            r"\b((?:IIT|NIT|IIIT|IIM|BITS|VIT|SRM|DTU|NSUT|COEP|RVCE|BMSCE|VJTI|NITK|NITT|MNIT|VNIT)"
            r"(?:[\s,\-]+[A-Z][A-Za-z.\-]+){0,3})\b"
        )
        m = acronym_pattern.search(segment)
        if m:
            cleaned = _clean_college_candidate(m.group(1))
            if cleaned:
                return cleaned

    return None


def _is_secondary_school(name: str) -> bool:
    """Return True if an institution name looks like a secondary/high school rather than a college."""
    lowered = name.lower()
    return any(
        term in lowered
        for term in (
            "high school",
            "secondary school",
            "senior secondary",
            "public school",
            "convent school",
            "junior college",
            "pre-university",
            "matriculation",
            "higher secondary",
        )
    )


def _extract_college_name(edu_lines: List[str], full_lines: List[str]) -> Optional[str]:
    """Extract the student's actual college or university name from resume lines."""
    secondary_fallback: Optional[str] = None

    # First inspect extracted education lines
    for line in edu_lines:
        segments = re.split(r"\s*(?:\||;|—|–|\s-\s|,)\s*", line)
        for seg in segments:
            found = _match_institution_in_segment(seg, allow_acronyms=True)
            if found:
                if not _is_secondary_school(found):
                    return found
                secondary_fallback = secondary_fallback or found
        found_whole = _match_institution_in_segment(line, allow_acronyms=True)
        if found_whole:
            if not _is_secondary_school(found_whole):
                return found_whole
            secondary_fallback = secondary_fallback or found_whole

    # Fallback: scan full resume lines for explicit College/University labels or clear institution names
    for raw_line in full_lines:
        cleaned_line = re.sub(r"\s+", " ", raw_line).strip()
        if not cleaned_line:
            continue
        segments = re.split(r"\s*(?:\||;|—|–|\s-\s|,)\s*", cleaned_line)
        for seg in segments:
            found = _match_institution_in_segment(seg, allow_acronyms=False)
            if found:
                if not _is_secondary_school(found):
                    return found
                secondary_fallback = secondary_fallback or found

    return secondary_fallback


def _extract_graduation_year(edu_lines: List[str], text: str) -> Optional[str]:
    """Extract graduation year (or expected graduation year) from education details."""
    edu_blob = "\n".join(edu_lines) if edu_lines else text

    # Explicit graduation labels anywhere in education or full text
    explicit_patterns = [
        r"(?:graduat(?:ion|ed|ing)|class\s+of|passing\s*(?:year|out)|passout|expected(?:\s+graduation)?|batch(?:\s+of)?)\s*[:\-]?\s*(?:[A-Za-z]{3,9}\s+)?((?:19|20)\d{2})",
        r"\b(?:19|20)\d{2}\s*[-–—to]+\s*((?:19|20)\d{2})\b",
    ]
    for pool in (edu_blob, text):
        for pat in explicit_patterns:
            m = re.search(pat, pool, flags=re.IGNORECASE)
            if m:
                return m.group(1)

    if edu_lines:
        years = re.findall(r"\b((?:19|20)\d{2})\b", edu_blob)
        if years:
            return str(max(int(y) for y in years))
        if re.search(r"\b(?:present|ongoing|pursuing|current)\b", edu_blob, flags=re.IGNORECASE):
            return "Pursuing"

    return None


def _extract_education_details(
    text: str,
    lines: List[str],
) -> Tuple[List[str], Optional[str], Optional[str], Optional[str], Optional[str]]:
    """Extract education lines, degree, department, college/university, and graduation year."""
    edu_lines = _extract_section_lines(
        lines,
        (
            "education",
            "education & training",
            "education details",
            "educational background",
            "educational qualifications",
            "educational qualification",
            "educational details",
            "academic background",
            "academic details",
            "academic profile",
            "academic record",
            "academic credentials",
            "academics",
            "qualifications",
            "scholastic record",
        ),
        max_lines=16,
    )

    if not edu_lines:
        edu_pattern = re.compile(
            r"\b(?:b\.?tech|b\.?e\.?|b\.?sc|bca|m\.?tech|m\.?sc|mca|bachelor|master|university|institute|college|cgpa|gpa|graduat)\b",
            re.IGNORECASE,
        )
        for raw_line in lines:
            cleaned = re.sub(r"\s+", " ", raw_line).strip()
            if cleaned and edu_pattern.search(cleaned):
                edu_lines.append(cleaned)
                if len(edu_lines) >= 5:
                    break

    edu_search_text = "\n".join(edu_lines) if edu_lines else text

    detected_degree: Optional[str] = None
    for pool in (edu_search_text, text):
        for pat, deg_name in DEGREE_MATCHERS:
            if re.search(pat, pool, flags=re.IGNORECASE):
                if deg_name in DEGREE_OPTIONS:
                    detected_degree = deg_name
                    break
        if detected_degree:
            break

    detected_department: Optional[str] = None
    for pool in (edu_search_text, text):
        for pat, dept_name in DEPARTMENT_MATCHERS:
            if re.search(pat, pool, flags=re.IGNORECASE):
                if dept_name in DEPARTMENT_OPTIONS:
                    detected_department = dept_name
                    break
        if detected_department:
            break

    detected_college = _extract_college_name(edu_lines, lines)
    graduation_year = _extract_graduation_year(edu_lines, text)

    return edu_lines, detected_degree, detected_department, detected_college, graduation_year


def _extract_experience_details(lines: List[str]) -> List[str]:
    """Extract work experience, internship, or project highlights."""
    exp_lines = _extract_section_lines(
        lines,
        (
            "work experience",
            "professional experience",
            "experience",
            "internships",
            "internship",
            "employment",
        ),
        max_lines=6,
    )
    if exp_lines:
        return exp_lines

    # Fallback for freshers who only list Projects or Intern keywords
    proj_lines = _extract_section_lines(lines, ("projects", "academic projects"), max_lines=4)
    if proj_lines:
        return proj_lines

    exp_pattern = re.compile(
        r"\b(?:intern|internship|developer|analyst|engineer|worked|built|developed|\d+\+?\s*(?:years?|months?))\b",
        re.IGNORECASE,
    )
    fallback: List[str] = []
    for raw_line in lines:
        cleaned = re.sub(r"\s+", " ", raw_line).strip(" \t•|-*")
        if len(cleaned) > 12 and exp_pattern.search(cleaned):
            fallback.append(cleaned)
            if len(fallback) >= 4:
                break
    return fallback


def analyze_resume_pdf(
    pdf_bytes: bytes,
    filename: str,
    known_catalog_skills: List[str],
) -> ResumeAnalysis:
    """Parse a PDF resume and extract skills, education, experience, and profile hints."""
    raw_text, page_count = extract_text_from_pdf(pdf_bytes)
    lines = raw_text.splitlines()

    catalog_skills, domain_skills = _extract_skills_from_text(raw_text, known_catalog_skills)
    extracted_skills = list(dict.fromkeys(catalog_skills + domain_skills))

    candidate_name = _extract_candidate_name(lines)
    (
        edu_lines,
        detected_degree,
        detected_department,
        detected_college,
        graduation_year,
    ) = _extract_education_details(raw_text, lines)
    exp_lines = _extract_experience_details(lines)

    return ResumeAnalysis(
        filename=filename,
        page_count=page_count,
        raw_text=raw_text,
        candidate_name=candidate_name,
        detected_college=detected_college,
        detected_degree=detected_degree,
        detected_department=detected_department,
        graduation_year=graduation_year,
        extracted_skills=extracted_skills,
        catalog_skills=catalog_skills,
        domain_skills=domain_skills,
        education_lines=edu_lines,
        experience_lines=exp_lines,
    )
