from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.services.resume_parser import parse_resume_text
from app.services.scraper import clean_text


def get_client() -> TestClient:
    db.init_db()
    return TestClient(app)


def test_health_check():
    with get_client() as client:
        response = client.get("/status")
        assert response.status_code == 200
        assert response.json()["status"] in {"ok", "degraded"}


def test_user_create_and_fetch():
    payload = {
        "name": "Vincent Test",
        "email": "vincent@example.com",
        "phone": "1234567890",
        "location": "Calgary",
        "work_history": ["Built backend APIs with Python and FastAPI."],
        "education": ["BSc Software Engineering"],
        "skills": ["Python", "FastAPI", "SQL", "Docker"],
    }
    with get_client() as client:
        create_response = client.post("/api/users", json=payload)
        assert create_response.status_code == 201
        user_id = create_response.json()["id"]

        fetch_response = client.get(f"/api/users/{user_id}")
        assert fetch_response.status_code == 200
        assert fetch_response.json()["email"] == payload["email"]


def test_resume_analysis_with_text():
    payload = {
        "resume_text": "Python FastAPI SQL Docker machine learning REST APIs.",
        "job_description_text": "Looking for a Python backend engineer with FastAPI, SQL, Docker, APIs, and AWS experience.",
    }
    with get_client() as client:
        response = client.post("/api/resume/analyze", json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body["job_description_source"] == "provided_text"
        assert body["score"] >= 50
        assert "python" in [skill.lower() for skill in body["matched_skills"]]


def test_autofill_preview_and_dashboard_flow():
    user_payload = {
        "name": "Vincent Test",
        "email": "vincent@example.com",
        "phone": "1234567890",
        "location": "Calgary",
        "work_history": ["Built backend APIs with Python and FastAPI."],
        "education": ["BSc Software Engineering"],
        "skills": ["Python", "FastAPI", "SQL", "Docker"],
    }
    with get_client() as client:
        user_response = client.post("/api/users", json=user_payload)
        user_id = user_response.json()["id"]

        autofill_response = client.post("/api/autofill/preview", json={"user_profile": user_payload})
        assert autofill_response.status_code == 200
        assert autofill_response.json()["fields"]["email"] == user_payload["email"]

        application_response = client.post(
            "/api/applications",
            json={
                "user_id": user_id,
                "company": "PMA",
                "role": "Backend Engineer",
                "status": "submitted",
                "job_url": "https://example.com/jobs/1",
                "notes": "Submitted with tailored resume",
            },
        )
        assert application_response.status_code == 201

        list_response = client.get(f"/api/users/{user_id}/applications")
        assert list_response.status_code == 200
        assert list_response.json()[0]["status"] == "submitted"


def test_generate_answer_with_text():
    payload = {
        "question": "Why are you a good fit for this role?",
        "user_profile": {
            "name": "Vincent Test",
            "email": "vincent@example.com",
            "work_history": ["building backend APIs and AI integrations"],
            "education": ["BSc Software Engineering"],
            "skills": ["Python", "FastAPI", "LLM", "SQL"],
        },
        "job_description_text": "Need a backend engineer who can build AI-powered APIs and integrate data workflows.",
    }
    with get_client() as client:
        response = client.post("/api/generate/answer", json=payload)
        assert response.status_code == 200
        assert "Python" in response.json()["answer"]


def test_resume_parser_extracts_structure():
    parsed = parse_resume_text(
        "Vincent Test\nBuilt backend APIs with Python and FastAPI.\nBSc Software Engineering\nWorked with SQL and Docker."
    )
    assert "python" in parsed["skills"]
    assert parsed["education"]


def test_scraper_clean_text_removes_noise():
    html = "<html><body><nav>menu</nav><main><h1>Backend Engineer</h1><p>Need Python and SQL</p></main><footer>footer</footer></body></html>"
    text = clean_text(html)
    assert "menu" not in text.lower()
    assert "footer" not in text.lower()
    assert "backend engineer" in text.lower()


def test_api_key_protection_when_enabled():
    with patch("app.main.settings.app_api_key", "secret-key"):
        with get_client() as client:
            denied = client.post("/api/users", json={"name": "A", "email": "a@b.c", "work_history": [], "education": [], "skills": []})
            assert denied.status_code == 401
            allowed = client.post(
                "/api/users",
                headers={"x-api-key": "secret-key"},
                json={"name": "A", "email": "a@b.c", "work_history": [], "education": [], "skills": []},
            )
            assert allowed.status_code == 201
