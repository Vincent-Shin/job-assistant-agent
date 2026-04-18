# Job Assistant Agents Requirement Checklist (Backend + Data Scientist)

This checklist maps the current MVP implementation to the role-specific requirements in the Weeks 1-3 assignment.

## Backend Engineer

- [x] System architecture diagram exists (`docs/architecture.md`).
- [x] API layer implemented with FastAPI (`app/main.py`).
- [x] Database connection and schema setup implemented (`app/db.py` with SQLite).
- [x] Required endpoints implemented:
  - `POST /api/users`
  - `GET /api/users/{user_id}`
  - `POST /api/resume/analyze`
  - `POST /api/generate/answer`
- [x] Additional useful endpoints implemented:
  - `POST /api/autofill/preview`
  - `POST /api/applications`
  - `GET /api/users/{user_id}/applications`
  - `GET /status`
- [x] Logging integrated at request and service level.
- [x] Local container setup included (`Dockerfile`, `docker-compose.yml`).
- [x] API key middleware implemented (`X-API-Key` via `.env`).

## Data Scientist

- [x] Agent workflows documented with flowcharts (`docs/agent-workflows.md`).
- [x] Scraper tool implemented with site-specific extraction and generic fallback (`app/services/scraper.py`).
- [x] Scraper coverage includes LinkedIn, Indeed, Greenhouse, and Lever logic.
- [x] Prompt templates implemented for resume scoring and tailored answer (`app/services/prompts.py`).
- [x] Few-shot example included for resume scoring prompt.
- [x] Structured JSON output enforced for resume scoring.
- [x] JSON parsing supports raw JSON, markdown code fences, and embedded JSON blocks.
- [x] Model output schema is validated before response mapping.
- [x] Fallback to heuristic scoring if model output is malformed.
- [x] End-to-end service function implemented for resume scoring (`analyze_resume_and_jd`).
- [x] End-to-end service function implemented for answer generation (`generate_tailored_answer`).
- [x] Data contracts documented (`docs/data-contracts.md`).

## Testing Coverage

- [x] Automated API tests exist (`tests/test_api.py`).
- [x] Tests cover both happy-path and error-path endpoint behavior.
- [x] Tests cover JSON parser robustness and fallback logic.
- [x] Tests cover scraper extraction behavior for multiple job-site patterns.

## Remaining Optional Improvements (Not Required for Weeks 1-3 MVP)

- [ ] Browser extension or polished frontend UI.
- [ ] Production monitoring stack (error tracking/APM).
- [ ] Persistent cloud deployment (Render/Railway/Azure/AWS).
- [ ] Formal quality benchmark suite for prompt output consistency across many samples.
