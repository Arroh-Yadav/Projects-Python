"""LLM client selection and safe fallback.

This module selects between configured LLM providers and the local deterministic
analyzer. Provider-specific clients are placeholders and intentionally not
implemented to avoid accidental API calls or costs. When no API key is set for
the chosen provider, the module falls back to analyzer.analyze().
"""

from __future__ import annotations

import json
import logging
from typing import Optional

import config
from analyzer import analyze, AnalysisResult, Recommendation
from prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE

logger = logging.getLogger(__name__)


def _provider_available(provider: str) -> bool:
    provider = provider.lower() if provider else ""
    if provider == "mock":
        return True
    if provider == "gemini":
        return bool(config.GEMINI_API_KEY)
    if provider == "openai":
        return bool(config.OPENAI_API_KEY)
    return False


def _map_recommendation_color(verdict: str) -> str:
    v = (verdict or "").lower()
    if v.startswith("apply"):
        return "green"
    if v.startswith("consider"):
        return "orange"
    return "red"


def _call_openai(resume_text: str, job_text: str) -> AnalysisResult:
    try:
        import openai
    except Exception as e:
        raise NotImplementedError("openai library not installed") from e

    if not config.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY not configured")

    openai.api_key = config.OPENAI_API_KEY

    user_prompt = USER_PROMPT_TEMPLATE.format(job_description=job_text, resume=resume_text)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    # Basic safeguards
    max_tokens = 1024

    resp = openai.ChatCompletion.create(
        model=config.OPENAI_MODEL,
        messages=messages,
        temperature=0.0,
        max_tokens=max_tokens,
        timeout=config.TIMEOUT,
    )

    content = resp.choices[0].message.content.strip()

    # Expect JSON in response; try to parse
    try:
        parsed = json.loads(content)
        score = parsed.get("matching_score")
        matching_skills = parsed.get("matching_skills", [])
        missing_skills = parsed.get("missing_skills", [])
        verdict = parsed.get("recommendation")
        reason = parsed.get("recommendation_reason", "")
        prep = parsed.get("preparation_tips", [])
        further = parsed.get("further_help_steps", [])

        rec = Recommendation(verdict=verdict, reason=reason, color=_map_recommendation_color(verdict))

        return AnalysisResult(
            matching_score=float(score) if score is not None else 0.0,
            matching_skills=list(matching_skills),
            missing_skills=list(missing_skills),
            recommendation=rec,
            preparation_tips=list(prep),
            further_help_steps=list(further),
        )
    except Exception:
        logger.exception("Failed to parse OpenAI response as JSON; falling back to local analyzer.")
        return analyze(resume_text, job_text)


def _call_gemini(resume_text: str, job_text: str) -> AnalysisResult:
    # Attempt to use google-generative-ai if installed
    try:
        import google.generativeai as genai
    except Exception as e:
        raise NotImplementedError("google.generativeai library not installed") from e

    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY not configured")

    genai.configure(api_key=config.GEMINI_API_KEY)

    prompt = SYSTEM_PROMPT + "\n" + USER_PROMPT_TEMPLATE.format(job_description=job_text, resume=resume_text)

    # Basic call — actual API may differ depending on package version; treat as experimental
    response = genai.generate_text(model=config.GEMINI_MODEL, prompt=prompt, max_output_tokens=1024)
    content = response.text.strip()

    try:
        parsed = json.loads(content)
        score = parsed.get("matching_score")
        matching_skills = parsed.get("matching_skills", [])
        missing_skills = parsed.get("missing_skills", [])
        verdict = parsed.get("recommendation")
        reason = parsed.get("recommendation_reason", "")
        prep = parsed.get("preparation_tips", [])
        further = parsed.get("further_help_steps", [])

        rec = Recommendation(verdict=verdict, reason=reason, color=_map_recommendation_color(verdict))

        return AnalysisResult(
            matching_score=float(score) if score is not None else 0.0,
            matching_skills=list(matching_skills),
            missing_skills=list(missing_skills),
            recommendation=rec,
            preparation_tips=list(prep),
            further_help_steps=list(further),
        )
    except Exception:
        logger.exception("Failed to parse Gemini response as JSON; falling back to local analyzer.")
        return analyze(resume_text, job_text)


def _call_mock(resume_text: str, job_text: str) -> AnalysisResult:
    """Return the deterministic analyzer result but wrap it as if an LLM produced it.

    This is a free, local mock useful for demos and testing without calling real APIs.
    """
    res = analyze(resume_text, job_text)
    # Simulate a textual recommendation field like an LLM might provide
    return res


def _call_llm_provider(provider: str, resume_text: str, job_text: str) -> AnalysisResult:
    provider = provider.lower()

    if provider == "openai":
        return _call_openai(resume_text, job_text)
    if provider == "gemini":
        return _call_gemini(resume_text, job_text)
    if provider == "mock":
        return _call_mock(resume_text, job_text)

    raise NotImplementedError(f"Provider '{provider}' not supported")


def call_llm_or_local(resume_text: str, job_text: str, preferred_provider: Optional[str] = None) -> AnalysisResult:
    """Attempt to use a configured LLM provider, otherwise run local analyzer.

    - preferred_provider: override config.MODEL_PROVIDER for this call
    """
    provider = (preferred_provider or config.MODEL_PROVIDER or "").lower()

    # Respect global USE_LLM flag — avoid accidental live API calls
    if not config.USE_LLM:
        logger.info("USE_LLM is false — using local analyzer.")
        return analyze(resume_text, job_text)

    if provider and _provider_available(provider):
        logger.info("Provider '%s' configured; attempting LLM call.", provider)
        try:
            return _call_llm_provider(provider, resume_text, job_text)
        except NotImplementedError as e:
            logger.warning("LLM provider client not available: %s — falling back to local analyzer.", e)
            return analyze(resume_text, job_text)
        except Exception as e:
            logger.exception("LLM provider call failed; falling back to local analyzer. Error: %s", e)
            return analyze(resume_text, job_text)

    logger.info("No configured LLM provider available — using local analyzer.")
    return analyze(resume_text, job_text)


__all__ = ["call_llm_or_local"]
