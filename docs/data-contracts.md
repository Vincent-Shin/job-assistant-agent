# Data Contracts

## User Profile Request
```json
{
  "name": "Vincent Test",
  "email": "vincent@example.com",
  "phone": "1234567890",
  "location": "Calgary",
  "work_history": ["Built backend APIs with Python and FastAPI."],
  "education": ["BSc Software Engineering"],
  "skills": ["Python", "FastAPI", "SQL", "Docker"]
}
```

## Resume Analysis Request
```json
{
  "resume_text": "Python FastAPI SQL Docker machine learning REST APIs.",
  "job_description_text": "Looking for a Python backend engineer with FastAPI, SQL, Docker, APIs, and AWS experience."
}
```

## Resume Analysis by File Request (multipart/form-data)
- `resume_file`: binary file (`.txt`, `.md`, `.pdf`, `.docx`)
- `job_description_text`: optional string
- `job_url`: optional string URL

## Resume Analysis Response
```json
{
  "score": 83,
  "matched_skills": ["api", "docker", "fastapi", "python", "sql"],
  "missing_skills": ["aws"],
  "suggestions": [
    "Add evidence for these missing skills: aws.",
    "Quantify impact in your resume bullets with metrics.",
    "Mirror keywords from the job description in your summary and experience."
  ],
  "job_description_source": "provided_text",
  "scraped_url": null
}
```

## Tailored Answer Request
```json
{
  "question": "Why are you a good fit for this role?",
  "user_profile": {
    "name": "Vincent Test",
    "email": "vincent@example.com",
    "work_history": ["building backend APIs and AI integrations"],
    "education": ["BSc Software Engineering"],
    "skills": ["Python", "FastAPI", "LLM", "SQL"]
  },
  "job_description_text": "Need a backend engineer who can build AI-powered APIs and integrate data workflows."
}
```

## Application Dashboard Record
```json
{
  "user_id": 1,
  "company": "PMA",
  "role": "Backend Engineer",
  "status": "submitted",
  "job_url": "https://example.com/jobs/1",
  "notes": "Submitted with tailored resume"
}
```
