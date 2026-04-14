from __future__ import annotations

import json
import logging
import re

import httpx

from ..config import settings
from ..schemas import ResumeAnalyzeResponse
from .scraper import scrape_job_description


logger = logging.getLogger(__name__)

COMMON_SKILLS = {
    "python",
    "sql",
    "fastapi",
    "flask",
    "django",
    "javascript",
    "typescript",
    "react",
    "next.js",
    "docker",
    "aws",
    "azure",
    "git",
    "machine learning",
    "deep learning",
    "nlp",
    "llm",
    "rag",
    "langchain",
    "pandas",
    "numpy",
    "postgresql",
    "mongodb",
    "api",
    "rest",
    "scrapy",
    "beautiful soup",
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


def _call_openai_compatible(prompt: str) -> dict:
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
    content = response.json()["choices"][0]["message"]["content"]
    return json.loads(content)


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
    logger.info("analyzing_resume source=%s", source)
    if settings.llm_provider == "openai" and settings.openai_api_key:
        prompt = (
            "Analyze the resume against the job description. "
            "Return JSON with keys: score (0-100 integer), matched_skills (array), "
            "missing_skills (array), suggestions (array). "
            f"Resume:\n{resume_text}\n\nJob description:\n{job_description_text}"
        )
        model_output = _call_openai_compatible(prompt)
        return ResumeAnalyzeResponse(
            score=model_output["score"],
            matched_skills=model_output["matched_skills"],
            missing_skills=model_output["missing_skills"],
            suggestions=model_output["suggestions"],
            job_description_source=source,
            scraped_url=scraped_url,
        )
    return _heuristic_analysis(resume_text, job_description_text, source, scraped_url)

