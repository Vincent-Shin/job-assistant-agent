from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import db
from .config import settings
from .logging_config import configure_logging
from .schemas import (
    ApplicationCreate,
    ApplicationRecord,
    AutofillPreviewRequest,
    AutofillPreviewResponse,
    GenerateAnswerRequest,
    GenerateAnswerResponse,
    ResumeAnalyzeRequest,
    ResumeAnalyzeResponse,
    UserProfile,
    UserProfileCreate,
)
from .services.analyzer import analyze_resume_and_jd
from .services.answer_generator import generate_tailored_answer
from .services.resume_file_parser import extract_resume_text


configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _is_public_path(path: str) -> bool:
    return path in {"/status", "/docs", "/openapi.json", "/redoc"}


def _is_local_client(request: Request) -> bool:
    if not request.client:
        return False
    return request.client.host in {"127.0.0.1", "localhost", "::1"}


@app.middleware("http")
async def require_api_key(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)
    if settings.app_api_key and not _is_public_path(request.url.path):
        # Local Swagger/UI testing should not be blocked in development mode.
        if settings.environment == "development" and _is_local_client(request):
            return await call_next(request)
        provided = request.headers.get("x-api-key")
        if provided != settings.app_api_key:
            return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key."})
    return await call_next(request)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        "request_completed",
        extra={
            "request_id": request_id,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    response.headers["x-request-id"] = request_id
    return response


@app.get("/status")
def health_check() -> dict[str, str | bool]:
    db_ok = db.check_database_health()
    return {"status": "ok" if db_ok else "degraded", "database": db_ok, "llm_provider": settings.llm_provider}


@app.post("/api/users", response_model=UserProfile, status_code=201)
def create_user(payload: UserProfileCreate) -> UserProfile:
    user_id = db.insert_user(payload.model_dump())
    user = db.fetch_user(user_id)
    assert user is not None
    return UserProfile(**user)


@app.get("/api/users/{user_id}", response_model=UserProfile)
def get_user(user_id: int) -> UserProfile:
    user = db.fetch_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    return UserProfile(**user)


@app.post("/api/autofill/preview", response_model=AutofillPreviewResponse)
def autofill_preview(payload: AutofillPreviewRequest) -> AutofillPreviewResponse:
    fields = payload.user_profile.model_dump()
    return AutofillPreviewResponse(fields=fields)


@app.post("/api/applications", response_model=ApplicationRecord, status_code=201)
def create_application(payload: ApplicationCreate) -> ApplicationRecord:
    user = db.fetch_user(payload.user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    application_id = db.insert_application(payload.model_dump())
    application = db.fetch_application(application_id)
    assert application is not None
    return ApplicationRecord(**application)


@app.get("/api/users/{user_id}/applications", response_model=list[ApplicationRecord])
def list_applications(user_id: int) -> list[ApplicationRecord]:
    user = db.fetch_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    return [ApplicationRecord(**record) for record in db.fetch_applications_for_user(user_id)]


@app.post("/api/resume/analyze", response_model=ResumeAnalyzeResponse)
def analyze_resume(payload: ResumeAnalyzeRequest) -> ResumeAnalyzeResponse:
    try:
        return analyze_resume_and_jd(
            resume_text=payload.resume_text,
            job_description_text=payload.job_description_text,
            job_url=str(payload.job_url) if payload.job_url else None,
        )
    except Exception as exc:
        logger.exception("resume_analysis_failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/resume/analyze/file", response_model=ResumeAnalyzeResponse)
async def analyze_resume_file(
    resume_file: UploadFile = File(...),
    job_description_text: str | None = Form(default=None),
    job_url: str | None = Form(default=None),
) -> ResumeAnalyzeResponse:
    try:
        content = await resume_file.read()
        resume_text = extract_resume_text(resume_file.filename or "", content)
        return analyze_resume_and_jd(
            resume_text=resume_text,
            job_description_text=job_description_text,
            job_url=job_url,
        )
    except Exception as exc:
        logger.exception("resume_file_analysis_failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/generate/answer", response_model=GenerateAnswerResponse)
def generate_answer(payload: GenerateAnswerRequest) -> GenerateAnswerResponse:
    try:
        return generate_tailored_answer(
            question=payload.question,
            user_profile=payload.user_profile,
            job_description_text=payload.job_description_text,
            job_url=str(payload.job_url) if payload.job_url else None,
        )
    except Exception as exc:
        logger.exception("answer_generation_failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
