from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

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


configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        "request method=%s path=%s status=%s duration_ms=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.get("/status")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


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
