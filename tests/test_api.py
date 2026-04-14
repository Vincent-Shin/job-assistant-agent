from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.services.resume_parser import parse_resume_text
from app.services.scraper import clean_text, extract_job_description_from_html, scrape_job_description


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


def test_linkedin_extractor_prefers_job_description_section():
    html = """
    <html><body>
    <div class="show-more-less-html__markup">
      <p>We are hiring a backend engineer with Python, FastAPI, SQL, Docker, and AWS experience.</p>
      <p>You will build APIs and work across production systems.</p>
    </div>
    </body></html>
    """
    text = extract_job_description_from_html("https://www.linkedin.com/jobs/view/123", html)
    assert "fastapi" in text.lower()
    assert "production systems" in text.lower()


def test_greenhouse_extractor_reads_main_content():
    html = """
    <html><body>
      <main>
        <h1>Software Engineer - AI Integrations</h1>
        <p>We need a Python developer with Django, REST APIs, LLMs, and PostgreSQL experience.</p>
        <p>The role includes backend engineering and AI workflow integrations.</p>
      </main>
    </body></html>
    """
    text = extract_job_description_from_html("https://job-boards.greenhouse.io/example/jobs/1", html)
    assert "python developer" in text.lower()
    assert "ai workflow integrations" in text.lower()


def test_lever_extractor_reads_posting_page():
    html = """
    <html><body>
      <div class="posting-page">
        <h1>Full-Stack Engineer</h1>
        <p>Build client-side and server-side web applications with Python, APIs, and cloud services.</p>
        <p>You will work with product teams and production systems.</p>
      </div>
    </body></html>
    """
    text = extract_job_description_from_html("https://jobs.lever.co/company/job-id", html)
    assert "server-side web applications" in text.lower()
    assert "production systems" in text.lower()


def test_indeed_security_check_returns_manual_fallback_guidance():
    class DummyResponse:
        status_code = 403
        text = "Security Check"

        def raise_for_status(self):
            return None

    class DummyClient:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, *args, **kwargs):
            return DummyResponse()

    with patch("app.services.scraper.httpx.Client", return_value=DummyClient()):
        try:
            scrape_job_description("https://www.indeed.com/viewjob?jk=abc")
            assert False, "Expected scrape_job_description to raise"
        except ValueError as exc:
            assert "Indeed blocked automated access" in str(exc)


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
