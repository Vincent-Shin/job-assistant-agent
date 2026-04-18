from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from ..config import settings
from ..schemas import ResumeAnalyzeResponse
from .prompts import build_resume_analysis_prompt
from .resume_parser import parse_resume_text
from .skills import COMMON_SKILLS
from .scraper import scrape_job_description


logger = logging.getLogger(__name__)


class ModelOutputParseError(ValueError):
    pass


def _ensure_string_list(value: Any, field_name: str) -> list[str]:
    if not isinstance(value, list):
        raise ModelOutputParseError(f"Field '{field_name}' must be an array.")
    normalized: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ModelOutputParseError(f"Field '{field_name}' must contain strings only.")
        cleaned = item.strip()
        if cleaned:
            normalized.append(cleaned)
    return normalized


def _normalize_model_output(parsed: dict[str, Any]) -> dict[str, Any]:
    candidate = parsed
    for key in ("result", "analysis", "data"):
        nested = candidate.get(key)
        if isinstance(nested, dict):
            candidate = nested
            break

    try:
        score = int(candidate["score"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ModelOutputParseError("Field 'score' must be present and numeric.") from exc

    if score < 0 or score > 100:
        raise ModelOutputParseError("Field 'score' must be between 0 and 100.")

    matched_skills = _ensure_string_list(candidate.get("matched_skills"), "matched_skills")
    missing_skills = _ensure_string_list(candidate.get("missing_skills"), "missing_skills")
    suggestions = _ensure_string_list(candidate.get("suggestions"), "suggestions")
    if not suggestions:
        raise ModelOutputParseError("Field 'suggestions' must contain at least one suggestion.")

    return {
        "score": score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "suggestions": suggestions,
    }


def _extract_skills(text: str) -> set[str]:
    lower = text.lower()
    found = {skill for skill in COMMON_SKILLS if skill in lower}
    tokens = re.findall(r"[a-zA-Z][a-zA-Z.+#-]{2,}", lower)
    for token in tokens:
        if token in {"team", "work", "using", "with", "role", "years"}:
            continue
        if token in COMMON_SKILLS:
            found.add(token)
    return found


def _heuristic_analysis(resume_text: str, job_text: str, source: str, scraped_url: str | None) -> ResumeAnalyzeResponse:
    resume_skills = _extract_skills(resume_text)
    job_skills = _extract_skills(job_text)
    matched = sorted(resume_skills & job_skills)
    missing = sorted(job_skills - resume_skills)
    score = 40
    if job_skills:
        score = int(min(100, max(15, round((len(matched) / len(job_skills)) * 100))))
    suggestions = []
    if missing:
        suggestions.append(f"Add evidence for these missing skills: {', '.join(missing[:5])}.")
    suggestions.append("Quantify impact in your resume bullets with metrics.")
    suggestions.append("Mirror keywords from the job description in your summary and experience.")
    return ResumeAnalyzeResponse(
        score=score,
        matched_skills=matched,
        missing_skills=missing,
        suggestions=suggestions,
        job_description_source=source,
        scraped_url=scraped_url,
    )


def _extract_balanced_json_objects(text: str) -> list[str]:
    objects: list[str] = []
    start_index: int | None = None
    depth = 0
    in_string = False
    escape = False
    for idx, ch in enumerate(text):
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            if depth == 0:
                start_index = idx
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start_index is not None:
                    objects.append(text[start_index : idx + 1])
                    start_index = None
    return objects


def _parse_model_json(content: str) -> dict[str, Any]:
    content = content.strip()
    if not content:
        raise ModelOutputParseError("Model output is empty.")

    try:
        direct = json.loads(content)
        if isinstance(direct, dict):
            return direct
    except json.JSONDecodeError:
        pass

    fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", content, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        fenced = fence_match.group(1).strip()
        try:
            parsed = json.loads(fenced)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    for candidate in _extract_balanced_json_objects(content):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue

    raise ModelOutputParseError("Unable to parse JSON object from model output.")


def _call_openai_compatible(prompt: str) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.openai_model,
        "messages": [
            {"role": "system", "content": "You are a precise job application analysis assistant. Always return valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    with httpx.Client(timeout=settings.request_timeout_seconds) as client:
        response = client.post(f"{settings.openai_base_url}/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
    payload_json = response.json()
    choices = payload_json.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ModelOutputParseError("Model response did not include choices.")
    content = choices[0].get("message", {}).get("content")
    if not isinstance(content, str):
        raise ModelOutputParseError("Model response content is missing or invalid.")
    parsed = _parse_model_json(content)
    return _normalize_model_output(parsed)


def analyze_resume_and_jd(resume_text: str, job_description_text: str | None = None, job_url: str | None = None) -> ResumeAnalyzeResponse:
    if not job_description_text and not job_url:
        raise ValueError("Provide either job_description_text or job_url.")
    source = "provided_text"
    scraped_url = None
    if not job_description_text and job_url:
        job_description_text = scrape_job_description(job_url)
        source = "scraped_url"
        scraped_url = job_url
    assert job_description_text is not None
    parsed_resume = parse_resume_text(resume_text)
    logger.info("analyzing_resume source=%s", source)
    if settings.llm_provider == "openai" and settings.openai_api_key:
        prompt = build_resume_analysis_prompt(resume_text, parsed_resume, job_description_text)
        try:
            model_output = _call_openai_compatible(prompt)
        except Exception as exc:
            logger.warning("model_call_failed_falling_back_to_heuristic error=%s", str(exc))
            return _heuristic_analysis(resume_text, job_description_text, source, scraped_url)
        return ResumeAnalyzeResponse(
            score=model_output["score"],
            matched_skills=model_output["matched_skills"],
            missing_skills=model_output["missing_skills"],
            suggestions=model_output["suggestions"],
            job_description_source=source,
            scraped_url=scraped_url,
        )
    return _heuristic_analysis(resume_text, job_description_text, source, scraped_url)
