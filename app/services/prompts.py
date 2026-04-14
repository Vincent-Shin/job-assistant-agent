from __future__ import annotations


RESUME_ANALYSIS_FEW_SHOT = """
Example input:
Resume skills: Python, FastAPI, SQL, Docker
Job description skills: Python, FastAPI, SQL, Docker, AWS

Example JSON output:
{
  "score": 82,
  "matched_skills": ["Python", "FastAPI", "SQL", "Docker"],
  "missing_skills": ["AWS"],
  "suggestions": [
    "Add one bullet that shows cloud deployment or AWS exposure.",
    "Quantify impact for backend features with latency, uptime, or throughput metrics.",
    "Mirror the exact JD wording in the summary and recent experience."
  ]
}
""".strip()


def build_resume_analysis_prompt(resume_text: str, parsed_resume: dict, job_description_text: str) -> str:
    return (
        "You are a precise job application analysis assistant. "
        "Analyze the resume against the job description and return valid JSON only. "
        "Required keys: score (0-100 integer), matched_skills (array), missing_skills (array), suggestions (array).\n\n"
        f"{RESUME_ANALYSIS_FEW_SHOT}\n\n"
        f"Parsed resume summary:\n{parsed_resume}\n\n"
        f"Raw resume text:\n{resume_text}\n\n"
        f"Job description:\n{job_description_text}"
    )


def build_tailored_answer_prompt(question: str, user_profile_json: str, job_description_text: str) -> str:
    return (
        "You are an expert job application writing assistant. "
        "Write a concise, personalized answer in under 180 words. "
        "Keep it specific, credible, and aligned with the role. "
        "Do not invent experience.\n\n"
        "Example style: I am a good fit because my background in Python backend APIs, data workflows, and team collaboration "
        "matches the job requirements. I have shipped features, worked with product goals, and can ramp quickly.\n\n"
        f"Question: {question}\n"
        f"User profile JSON: {user_profile_json}\n"
        f"Job description: {job_description_text}"
    )
