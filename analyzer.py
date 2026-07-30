"""Resume vs job description analysis logic."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from prompts import (
    APPLY_SCORE_THRESHOLD,
    CONSIDER_SCORE_THRESHOLD,
    DEFAULT_PREPARATION_TIPS,
    EXPERIENCE_CLOSE_THRESHOLD,
    EXPERIENCE_WEIGHT,
    FURTHER_HELP_STEPS,
    MAX_MISSING_SKILLS_FOR_APPLY,
    PREPARATION_TIP_TEMPLATES,
    RECOMMENDATION_REASONS,
    SEMANTIC_MODERATE_THRESHOLD,
    SEMANTIC_STRONG_THRESHOLD,
    SEMANTIC_WEIGHT,
    SKILLS_WEIGHT,
    UNKNOWN_EXPERIENCE_SCORE,
    VERDICT_APPLY,
    VERDICT_CONSIDER,
    VERDICT_PASS,
)

_SKILLS_PATH = Path(__file__).parent / "skills_db.json"
SKILLS: list[str] = json.loads(_SKILLS_PATH.read_text(encoding="utf-8"))


@dataclass
class Recommendation:
    verdict: str
    reason: str
    color: str


@dataclass
class AnalysisResult:
    matching_score: float
    matching_skills: list[str]
    missing_skills: list[str]
    recommendation: Recommendation
    preparation_tips: list[str]
    further_help_steps: list[str]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["recommendation"] = asdict(self.recommendation)
        return data


def extract_text_from_upload(uploaded_file) -> str:
    """Extract plain text from an uploaded PDF, DOCX, or TXT file."""
    name = uploaded_file.name.lower()
    data = uploaded_file.read()
    uploaded_file.seek(0)

    if name.endswith(".pdf"):
        reader = PdfReader(BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()

    if name.endswith(".docx"):
        doc = Document(BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs).strip()

    return data.decode("utf-8", errors="ignore").strip()


def extract_skills(text: str) -> set[str]:
    text_lower = text.lower()
    found: set[str] = set()
    for skill in SKILLS:
        if re.search(rf"\b{re.escape(skill.lower())}\b", text_lower):
            found.add(skill)
    return found


def extract_years_experience(text: str) -> float | None:
    patterns = [
        r"(\d+)\+?\s*years?\s*(?:of\s*)?(?:professional\s*)?experience",
        r"experience[:\s]+(\d+)\+?\s*years?",
        r"(\d+)\+?\s*years?\s*in\s",
    ]
    years: list[int] = []
    for pattern in patterns:
        years.extend(int(m) for m in re.findall(pattern, text.lower()))
    return float(max(years)) if years else None


def extract_required_years(jd: str) -> float | None:
    patterns = [
        r"(\d+)\+?\s*years?\s*(?:of\s*)?(?:experience|exp)",
        r"minimum\s*(?:of\s*)?(\d+)\+?\s*years?",
        r"at least\s*(\d+)\+?\s*years?",
    ]
    years: list[int] = []
    for pattern in patterns:
        years.extend(int(m) for m in re.findall(pattern, jd.lower()))
    return float(max(years)) if years else None


def _semantic_similarity(resume: str, jd: str) -> float:
    if not resume.strip() or not jd.strip():
        return 0.0
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([resume, jd])
    return float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])


def _skills_breakdown(resume_skills: set[str], jd_skills: set[str]) -> dict:
    if not jd_skills:
        return {
            "score": 0.0,
            "matched": [],
            "missing": [],
            "extra": sorted(resume_skills),
        }

    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills
    extra = resume_skills - jd_skills
    score = (len(matched) / len(jd_skills)) * 100

    return {
        "score": round(score, 1),
        "matched": sorted(matched),
        "missing": sorted(missing),
        "extra": sorted(extra),
    }


def _experience_score(resume_years: float | None, required_years: float | None) -> float:
    if required_years is None:
        return 100.0
    if resume_years is None:
        return UNKNOWN_EXPERIENCE_SCORE
    if resume_years >= required_years:
        return 100.0
    return round((resume_years / required_years) * 100, 1)


def _overall_score(semantic: float, skills_pct: float, experience_pct: float) -> float:
    return round(
        (semantic * 100 * SEMANTIC_WEIGHT)
        + (skills_pct * SKILLS_WEIGHT)
        + (experience_pct * EXPERIENCE_WEIGHT),
        1,
    )


def _recommend(overall: float, missing_skills: list[str]) -> Recommendation:
    if overall >= APPLY_SCORE_THRESHOLD and len(missing_skills) <= MAX_MISSING_SKILLS_FOR_APPLY:
        verdict = VERDICT_APPLY
        color = "green"
    elif overall >= CONSIDER_SCORE_THRESHOLD:
        verdict = VERDICT_CONSIDER
        color = "orange"
    else:
        verdict = VERDICT_PASS
        color = "red"

    return Recommendation(
        verdict=verdict,
        reason=RECOMMENDATION_REASONS[verdict],
        color=color,
    )


def _build_preparation_tips(
    verdict: str,
    matching_skills: list[str],
    missing_skills: list[str],
    semantic_pct: float,
    experience_pct: float,
    required_years: float | None,
) -> list[str]:
    tips: list[str] = []

    if missing_skills:
        preview = ", ".join(missing_skills[:3])
        tips.append(PREPARATION_TIP_TEMPLATES["missing_skills"].format(skills=preview))

    if semantic_pct < SEMANTIC_STRONG_THRESHOLD:
        tips.append(PREPARATION_TIP_TEMPLATES["resume_keywords"])
    elif matching_skills:
        preview = ", ".join(matching_skills[:3])
        tips.append(PREPARATION_TIP_TEMPLATES["strong_match"].format(skills=preview))

    if required_years is not None and experience_pct < EXPERIENCE_CLOSE_THRESHOLD:
        years = f"{required_years:.0f}"
        tips.append(PREPARATION_TIP_TEMPLATES["experience_gap"].format(years=years))
    elif verdict == VERDICT_CONSIDER:
        tips.append(PREPARATION_TIP_TEMPLATES["consider_cover_letter"])
    elif verdict == VERDICT_PASS and matching_skills:
        preview = ", ".join(matching_skills[:3])
        tips.append(PREPARATION_TIP_TEMPLATES["pass_retarget"].format(skills=preview))

    unique_tips: list[str] = []
    for tip in tips:
        if tip not in unique_tips:
            unique_tips.append(tip)

    for fallback in DEFAULT_PREPARATION_TIPS:
        if len(unique_tips) >= 3:
            break
        if fallback not in unique_tips:
            unique_tips.append(fallback)

    return unique_tips[:3]


def analyze(resume_text: str, job_text: str) -> AnalysisResult:
    """Run full resume vs job description analysis and return structured results."""
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(job_text)
    resume_years = extract_years_experience(resume_text)
    required_years = extract_required_years(job_text)

    semantic = _semantic_similarity(resume_text, job_text)
    skills = _skills_breakdown(resume_skills, jd_skills)
    experience = _experience_score(resume_years, required_years)
    matching_score = _overall_score(semantic, skills["score"], experience)
    recommendation = _recommend(matching_score, skills["missing"])
    preparation_tips = _build_preparation_tips(
        verdict=recommendation.verdict,
        matching_skills=skills["matched"],
        missing_skills=skills["missing"],
        semantic_pct=semantic * 100,
        experience_pct=experience,
        required_years=required_years,
    )
    further_help_steps = FURTHER_HELP_STEPS[recommendation.verdict]

    return AnalysisResult(
        matching_score=matching_score,
        matching_skills=skills["matched"],
        missing_skills=skills["missing"],
        recommendation=recommendation,
        preparation_tips=preparation_tips,
        further_help_steps=further_help_steps,
    )
