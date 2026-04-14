from __future__ import annotations

import re

from .skills import COMMON_SKILLS


def parse_resume_text(resume_text: str) -> dict[str, object]:
    lower = resume_text.lower()
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    skills = sorted({skill for skill in COMMON_SKILLS if skill in lower})
    summary = lines[0] if lines else resume_text[:160]
    work_indicators = [line for line in lines if any(token in line.lower() for token in ("built", "developed", "implemented", "shipped", "designed"))]
    education_indicators = [line for line in lines if any(token in line.lower() for token in ("university", "bsc", "msc", "bachelor", "master"))]
    years = re.findall(r"\b(20\d{2}|19\d{2})\b", resume_text)
    return {
        "summary": summary,
        "skills": skills,
        "experience_highlights": work_indicators[:5],
        "education": education_indicators[:3],
        "year_mentions": years[:10],
    }
