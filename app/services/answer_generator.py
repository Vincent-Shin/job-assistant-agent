from __future__ import annotations

import logging

import httpx

from ..config import settings
from ..schemas import GenerateAnswerResponse, UserProfileCreate
from .prompts import build_tailored_answer_prompt
from .scraper import scrape_job_description


logger = logging.getLogger(__name__)


def _heuristic_answer(question: str, user_profile: UserProfileCreate, job_text: str) -> str:
    strengths = ", ".join(user_profile.skills[:4]) if user_profile.skills else "problem solving, ownership, and adaptability"
    experience = user_profile.work_history[0] if user_profile.work_history else "hands-on project work building software and data solutions"
    return (
        f"I am a strong fit for this role because my background in {strengths} aligns well with the job needs. "
        f"In my recent experience, I worked on {experience}. "
        f"I can contribute quickly by connecting technical execution to the role requirements, and I would tailor my work to the priorities described in this position. "
        f"For the question '{question}', I would emphasize measurable impact, collaboration, and fast learning."
    )


def _call_openai_compatible(prompt: str) -> str:
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.openai_model,
        "messages": [
            {"role": "system", "content": "You are an expert job application writing assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
    }
    with httpx.Client(timeout=settings.request_timeout_seconds) as client:
        response = client.post(f"{settings.openai_base_url}/chat/completions", headers=headers, json=payload)
        response.raise_for_status()
    payload_json = response.json()
    choices = payload_json.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Model response did not include choices.")
    content = choices[0].get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Model response content is missing or invalid.")
    return content


def generate_tailored_answer(question: str, user_profile: UserProfileCreate, job_description_text: str | None = None, job_url: str | None = None) -> GenerateAnswerResponse:
    if not job_description_text and not job_url:
        raise ValueError("Provide either job_description_text or job_url.")
    source = "provided_text"
    scraped_url = None
    if not job_description_text and job_url:
        job_description_text = scrape_job_description(job_url)
        source = "scraped_url"
        scraped_url = job_url
    assert job_description_text is not None
    logger.info("generating_answer source=%s", source)
    if settings.llm_provider == "openai" and settings.openai_api_key:
        prompt = build_tailored_answer_prompt(question, user_profile.model_dump_json(), job_description_text)
        try:
            answer = _call_openai_compatible(prompt)
        except Exception as exc:
            logger.warning("answer_model_call_failed_falling_back_to_heuristic error=%s", str(exc))
            answer = _heuristic_answer(question, user_profile, job_description_text)
    else:
        answer = _heuristic_answer(question, user_profile, job_description_text)
    return GenerateAnswerResponse(answer=answer, job_description_source=source, scraped_url=scraped_url)
