"""Model instructions, scoring config, and recommendation templates."""

# Scoring weights (must sum to 1.0)
SKILLS_WEIGHT = 0.50
SEMANTIC_WEIGHT = 0.25
EXPERIENCE_WEIGHT = 0.25

# Recommendation thresholds
APPLY_SCORE_THRESHOLD = 75
CONSIDER_SCORE_THRESHOLD = 55
MAX_MISSING_SKILLS_FOR_APPLY = 2

# Semantic similarity thresholds for strength bullets
SEMANTIC_STRONG_THRESHOLD = 70
SEMANTIC_MODERATE_THRESHOLD = 55
EXPERIENCE_CLOSE_THRESHOLD = 80

# Default experience score when years cannot be parsed from resume
UNKNOWN_EXPERIENCE_SCORE = 30.0

# Recommendation verdicts
VERDICT_APPLY = "Apply"
VERDICT_CONSIDER = "Consider applying"
VERDICT_PASS = "Pass"

RECOMMENDATION_REASONS = {
    VERDICT_APPLY: (
        "Strong overall match on skills, experience, and resume alignment. "
        "You meet most requirements — worth applying."
    ),
    VERDICT_CONSIDER: (
        "Moderate fit. You match several requirements but have notable gaps. "
        "Apply if you can address missing skills in a cover letter or portfolio."
    ),
    VERDICT_PASS: (
        "Low match against this job description. "
        "Consider roles that better align with your current skills and experience."
    ),
}

STRENGTH_FALLBACK = "Some transferable skills may still apply — review gaps below."

PREPARATION_TIP_TEMPLATES = {
    "missing_skills": "Focus on building hands-on experience with {skills} through a small project or tutorial you can add to your resume.",
    "resume_keywords": "Tailor your resume to mirror key phrases from the job description so ATS and recruiters see a clearer role fit.",
    "experience_gap": "Highlight measurable achievements and projects that demonstrate equivalent experience to the {years} year requirement.",
    "strong_match": "Lead your application with matched skills ({skills}) in your summary and top bullet points.",
    "consider_cover_letter": "Use your cover letter to explain how your background maps to the role and address the biggest skill gaps directly.",
    "pass_retarget": "Retarget your search toward roles that emphasize {skills}, where your profile is already stronger.",
}

FURTHER_HELP_STEPS = {
    VERDICT_APPLY: [
        "Customize your resume headline and summary for this specific role and company.",
        "Prepare 2–3 examples that showcase your top matching skills in past projects or jobs.",
        "Submit the application promptly and follow up with a concise, role-specific note after one week.",
    ],
    VERDICT_CONSIDER: [
        "Rewrite resume bullets to emphasize matching skills and quantify impact where possible.",
        "Create a short portfolio piece or case study covering your most important missing skill.",
        "Apply while pairing the resume with a cover letter that bridges the identified gaps.",
    ],
    VERDICT_PASS: [
        "Save this job description as a target profile and compare it against similar roles you qualify for today.",
        "Pick one missing skill to upskill on over the next 4–6 weeks, then refresh your resume.",
        "Explore adjacent job titles that rely more heavily on your current matching skills.",
    ],
}

DEFAULT_PREPARATION_TIPS = [
    "Review the job description line by line and align your resume language with its requirements.",
    "Add quantified outcomes to your strongest relevant experience (metrics, scope, or impact).",
    "Ask a peer or mentor to review whether your resume clearly signals fit for this role.",
]

# LLM system prompt (for future model-based analysis)
SYSTEM_PROMPT = """You are a career advisor that compares resumes to job descriptions.

Given a resume and job description, analyze the fit and return:
- matching_score: integer 0-100
- matching_skills: skills present in both documents
- missing_skills: required skills absent from the resume
- recommendation: exactly one of "Apply", "Consider applying", or "Pass"
- recommendation_reason: two concise sentences explaining the recommendation
- preparation_tips: exactly three actionable tips to improve fit before applying
- further_help_steps: three concrete next steps the candidate should take

Be objective. Base scores on skills overlap, experience alignment, and role relevance.
Do not invent skills or experience not present in the inputs."""

USER_PROMPT_TEMPLATE = """Analyze this resume against the job description.

JOB DESCRIPTION:
{job_description}

RESUME:
{resume}

Return structured JSON with keys:
matching_score, matching_skills, missing_skills, recommendation, recommendation_reason,
preparation_tips, further_help_steps
"""
