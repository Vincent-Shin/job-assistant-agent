from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class UserProfileCreate(BaseModel):
    name: str = Field(min_length=1)
    email: str = Field(min_length=3)
    phone: str | None = None
    location: str | None = None
    work_history: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)


class UserProfile(UserProfileCreate):
    id: int
    created_at: str


class ResumeAnalyzeRequest(BaseModel):
    resume_text: str = Field(min_length=20)
    job_description_text: str | None = None
    job_url: HttpUrl | None = None


class ResumeAnalyzeResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    matched_skills: list[str]
    missing_skills: list[str]
    suggestions: list[str]
    job_description_source: Literal["provided_text", "scraped_url"]
    scraped_url: str | None = None


class GenerateAnswerRequest(BaseModel):
    question: str = Field(min_length=5)
    user_profile: UserProfileCreate
    job_description_text: str | None = None
    job_url: HttpUrl | None = None


class GenerateAnswerResponse(BaseModel):
    answer: str
    job_description_source: Literal["provided_text", "scraped_url"]
    scraped_url: str | None = None


class AutofillPreviewRequest(BaseModel):
    user_profile: UserProfileCreate


class AutofillPreviewResponse(BaseModel):
    fields: dict[str, str | list[str] | None]


class ApplicationCreate(BaseModel):
    user_id: int
    company: str = Field(min_length=1)
    role: str = Field(min_length=1)
    status: Literal[
        "not_submitted",
        "submitted",
        "received_initial_response",
        "interview_requested",
        "rejected_after_interview",
        "onsite_or_video_interview_requested",
        "rejected",
        "offer",
    ]
    job_url: str | None = None
    notes: str | None = None


class ApplicationRecord(ApplicationCreate):
    id: int
    created_at: str
