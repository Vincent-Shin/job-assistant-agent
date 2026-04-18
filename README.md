# Job Assistant Agent Backend MVP

This repository contains a 3-week submission MVP for the `Job Assistant Agent(s)` assignment with a backend-first implementation and data-science workflow support.

## Scope Implemented
- User profile API
- Autofill preview API
- Resume-to-JD scoring API
- Resume file parsing API (`txt`, `md`, `pdf`, `docx`)
- Tailored answer generation API
- Application status dashboard API
- Job description scraper
- Heuristic fallback plus OpenAI-compatible integration hooks
- API key protection via `X-API-Key`
- Structured JSON logging
- SQLite persistence
- Local tests

## Tech Stack
- FastAPI
- SQLite
- httpx
- BeautifulSoup
- pytest

## Run Locally
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Docs:
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/status`

## Environment
```env
APP_ENV=development
DATABASE_PATH=instance/job_assistant.db
LOG_LEVEL=INFO
APP_API_KEY=
LLM_PROVIDER=heuristic
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
REQUEST_TIMEOUT_SECONDS=45
```

If `APP_API_KEY` is set, send it in `X-API-Key` for all protected endpoints.

If `LLM_PROVIDER=openai` and `OPENAI_API_KEY` is configured, the resume analysis and answer generation endpoints call the OpenAI-compatible API. Otherwise they use deterministic local heuristics for demo reliability.

## API Endpoints
- `GET /status`
- `POST /api/users`
- `GET /api/users/{user_id}`
- `POST /api/autofill/preview`
- `POST /api/resume/analyze`
- `POST /api/resume/analyze/file` (multipart upload)
- `POST /api/generate/answer`
- `POST /api/applications`
- `GET /api/users/{user_id}/applications`

## Testing
```powershell
.\.venv\Scripts\python -m pytest -q
```

## Simple Frontend (for endpoint testing)
A lightweight frontend is included in `frontend/` to test Backend + Data Scientist flows without building a full React app.

Run it locally:
```powershell
cd frontend
python -m http.server 5500
```

Then open:
- `http://127.0.0.1:5500`

Make sure backend is running at `http://127.0.0.1:8000` (or change Base URL in the page).

## Benchmark and Quality Tracking
Run a repeatable benchmark for Resume Scoring quality:
```powershell
.\.venv\Scripts\python scripts/run_agent_benchmark.py
```

Outputs:
- `docs/benchmark-results/*.json`
- `docs/benchmark-results/*.md`

Quality monitoring notes:
- [Model Quality Monitoring](docs/model-quality-monitoring.md)

## Deployment
Local container workflow is included:
```powershell
docker compose up --build
```

The backend is designed to be deployed to any container platform such as Render, Railway, Fly.io, Azure Container Apps, or AWS ECS.

## Supporting Docs
- [Architecture](docs/architecture.md)
- [Agent Workflows](docs/agent-workflows.md)
- [Data Contracts](docs/data-contracts.md)

## Scraper Validation Notes
- `LinkedIn`: validated live
- `Greenhouse`: validated live
- `Lever`: validated live
- `Indeed`: often returns a security check to automated clients, so the intended fallback is to paste the JD text manually
