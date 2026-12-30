import io
import os
import shutil
import socket
from pathlib import Path

import pytest

_TEST_DATA_DIR = Path(__file__).resolve().parents[1] / ".test-data"
shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)

os.environ["CAREEROS_DATA_DIR"] = str(_TEST_DATA_DIR)
os.environ["CAREEROS_OLLAMA_ENABLED"] = "false"

from fastapi.testclient import TestClient

from app.main import app
from app.utils.text import resolve_external_url, validate_external_url


def make_client():
    return TestClient(app)


def test_health():
    with make_client() as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert client.get("/api/v1/health").json()["version"] == "v1"


def test_external_url_validation_blocks_local_targets():
    blocked = [
        "http://127.0.0.1/jobs/1",
        "http://localhost/jobs/1",
        "http://localhost:8000/jobs/1",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/jobs/1",
        "ftp://example.com/jobs/1",
        "https://user:pass@example.com/jobs/1",
    ]
    for url in blocked:
        with pytest.raises(ValueError):
            validate_external_url(url)


def test_external_url_validation_uses_resolved_addresses(monkeypatch):
    def public_addrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port or 443))]

    monkeypatch.setattr("app.utils.text.socket.getaddrinfo", public_addrinfo)
    assert validate_external_url("https://jobs.example.com/posting/1") == "https://jobs.example.com/posting/1"

    def private_addrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.8", port or 443))]

    monkeypatch.setattr("app.utils.text.socket.getaddrinfo", private_addrinfo)
    with pytest.raises(ValueError):
        validate_external_url("https://internal.example.com/posting/1")


def test_import_url_preview_rejects_local_targets():
    with make_client() as client:
        response = client.post("/api/v1/jobs/import-url/preview", json={"url": "http://127.0.0.1/jobs/1"})
        assert response.status_code == 422


def test_ai_status_reports_unavailable_without_ollama():
    with make_client() as client:
        response = client.get("/api/v1/ai/status")
        assert response.status_code == 200
        payload = response.json()
        assert payload["provider"] == "ai.ollama"
        assert payload["enabled"] is False
        assert payload["available"] is False
        assert payload["error"]


def test_profile_and_job_match_workflow():
    with make_client() as client:
        profile_payload = {
            "full_name": "Ada Lovelace",
            "headline": "Backend Engineer",
            "location": "Remote",
            "target_roles": ["backend engineer"],
            "preferred_locations": ["Remote"],
            "employment_preferences": ["full_time"],
            "skills": [
                {"name": "Python", "verified": True, "proficiency": "advanced"},
                {"name": "SQL", "verified": True},
                {"name": "FastAPI", "verified": False},
            ],
            "experiences": [
                {"title": "Backend Engineer", "company": "Analytical Engines", "is_current": True, "verified": True}
            ],
        }
        response = client.put("/api/v1/profile", json=profile_payload)
        assert response.status_code == 200
        assert response.json()["unverified_items"] >= 1

        job_payload = {
            "title": "Senior Backend Engineer",
            "company_name": "CareerOS Labs",
            "location": "Remote",
            "employment_type": "full_time",
            "experience_level": "senior",
            "description": "Build Python FastAPI services with SQL and PostgreSQL.",
            "required_skills": ["Python", "SQL"],
            "preferred_skills": ["PostgreSQL", "Docker"],
            "application_url": "https://example.com/jobs/1",
            "source": "manual",
            "source_posting_id": "job-1",
        }
        response = client.post("/api/v1/jobs", json=job_payload)
        assert response.status_code == 201
        job = response.json()
        assert "Python" in job["required_skills"]

        matches = client.get("/api/v1/jobs/matches").json()
        assert matches["total"] >= 1
        assert matches["items"][0]["job_id"] == job["id"]
        assert matches["items"][0]["matched_skills"]

        detail = client.get(f"/api/v1/jobs/{job['id']}").json()
        assert detail["match"]["overall_score"] > 0


def test_application_lifecycle_and_analytics():
    with make_client() as client:
        client.put("/api/v1/profile", json={"full_name": "Grace Hopper", "skills": [{"name": "Python", "verified": True}]})
        job = client.post("/api/v1/jobs", json={
            "title": "Platform Engineer",
            "company_name": "Navy Systems",
            "description": "Python APIs and SQL databases.",
            "required_skills": ["Python"],
            "source_posting_id": "job-2",
        }).json()
        app_response = client.post("/api/v1/applications", json={"job_id": job["id"], "status": "interested"})
        assert app_response.status_code == 201
        application = app_response.json()
        assert application["title"] == job["title"]

        updated = client.patch(f"/api/v1/applications/{application['id']}", json={"status": "applied"})
        assert updated.status_code == 200
        assert updated.json()["applied_at"] is not None
        assert any(item["activity_type"] == "status_change" for item in updated.json()["activities"])

        kanban = client.get("/api/v1/applications/kanban").json()
        assert any(column["status"] == "applied" and column["applications"] for column in kanban["columns"])

        overview = client.get("/api/v1/analytics/overview").json()
        assert overview["metrics"]["total_jobs"] >= 1
        assert overview["metrics"]["applications_submitted"] >= 1


def test_resume_upload_analyze_optimize_export():
    with make_client() as client:
        client.put("/api/v1/profile", json={"full_name": "Katherine Johnson", "skills": [{"name": "Python", "verified": True}]})
        resume_text = """Katherine Johnson
katherine@example.com
+1 555 0100

Experience
Backend Engineer at Orbital Mechanics
- Built Python APIs used by 40 engineers.
- Improved SQL query performance by 35%.

Education
B.S. Mathematics

Skills
Python, SQL, FastAPI
"""
        response = client.post(
            "/api/v1/resumes",
            files={"file": ("resume.txt", io.BytesIO(resume_text.encode()), "text/plain")},
            data={"title": "Katherine Resume"},
        )
        assert response.status_code == 201
        resume = response.json()
        assert resume["version_count"] == 1

        analysis = client.post(f"/api/v1/resumes/{resume['id']}/analyze").json()
        assert analysis["ats_score"] > 0
        assert analysis["ai_available"] is False

        job = client.post("/api/v1/jobs", json={
            "title": "Data Platform Engineer",
            "company_name": "Trajectory",
            "description": "Python, SQL, FastAPI, Docker.",
            "required_skills": ["Python", "SQL"],
            "preferred_skills": ["Docker"],
            "source_posting_id": "job-3",
        }).json()
        optimized = client.post(f"/api/v1/resumes/{resume['id']}/optimize", json={"job_id": job["id"], "create_draft": True})
        assert optimized.status_code == 200
        payload = optimized.json()
        assert payload["requires_user_approval"] is True
        assert payload["draft_version_id"] is not None
        assert payload["ai_available"] is False
        assert payload["draft_ai_generated"] is False

        exported = client.get(f"/api/v1/resumes/{resume['id']}/export?format=txt")
        assert exported.status_code == 200
        assert "Katherine Johnson" in exported.text


def test_plugins_and_settings():
    with make_client() as client:
        plugins = client.get("/api/v1/plugins").json()
        assert any(plugin["id"] == "ai.ollama" for plugin in plugins)
        health = client.post("/api/v1/plugins/ai.ollama/health")
        assert health.status_code == 200
        assert health.json()["health_status"] in {"healthy", "unavailable", "error"}

        settings = client.get("/api/v1/settings").json()
        assert settings["ai"]["provider"] == "ollama"
        assert "default_model" in settings["ai"]
        assert "embedding_model" in settings["ai"]
        assert client.put("/api/v1/settings/preferences/ui", json={"value": {"theme": "dark"}}).status_code == 200
        export = client.get("/api/v1/settings/export").json()
        assert "profile" in export


def test_ai_structured_json_extraction():
    from app.services.ai_service import _extract_json

    assert _extract_json('```json\n{"ok": true}\n```') == {"ok": True}
    assert _extract_json('prefix {"a": 1} suffix') == {"a": 1}
    with pytest.raises(ValueError):
        _extract_json("not json")


def test_external_url_resolve_returns_validated_addresses(monkeypatch):
    def public_addrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port or 443))]

    monkeypatch.setattr("app.utils.text.socket.getaddrinfo", public_addrinfo)
    url, host, port, addresses = resolve_external_url("https://jobs.example.com/posting/1")
    assert url == "https://jobs.example.com/posting/1"
    assert host == "jobs.example.com"
    assert addresses == ["93.184.216.34"]


def test_pinned_backend_connects_to_validated_ip():
    import httpcore

    from app.utils.http import _PinnedBackend

    calls = []

    def fake_connect(self, host, port, timeout=None, local_address=None, socket_options=None):
        calls.append((host, port))
        return "stream"

    original = httpcore.SyncBackend.connect_tcp
    httpcore.SyncBackend.connect_tcp = fake_connect
    try:
        backend = _PinnedBackend(["93.184.216.34"])
        assert backend.connect_tcp("jobs.example.com", 443) == "stream"
    finally:
        httpcore.SyncBackend.connect_tcp = original
    assert calls == [("93.184.216.34", 443)]


def test_matching_weights_are_validated_and_normalized():
    from app.services.matching_service import validate_matching_weights

    assert validate_matching_weights({"skill": 2, "eligibility": 1, "suitability": 1}) == {"skill": 0.5, "eligibility": 0.25, "suitability": 0.25}
    with pytest.raises(ValueError):
        validate_matching_weights({"skill": -1})
    with pytest.raises(ValueError):
        validate_matching_weights({"skill": 0, "eligibility": 0, "suitability": 0})


def test_application_status_validation_and_terminal_transition():
    with make_client() as client:
        app_response = client.post("/api/v1/applications", json={"title": "Engineer", "company_name": "Acme", "status": "interested"})
        assert app_response.status_code == 201
        application = app_response.json()

        bad = client.patch(f"/api/v1/applications/{application['id']}", json={"status": "not_a_status"})
        assert bad.status_code == 422

        rejected = client.patch(f"/api/v1/applications/{application['id']}", json={"status": "rejected", "rejection_reason": "No response"})
        assert rejected.status_code == 200
        reopened = client.patch(f"/api/v1/applications/{application['id']}", json={"status": "applied"})
        assert reopened.status_code == 422
        assert "cannot be moved back" in reopened.json()["error"]["message"]


def test_resume_upload_rejects_signature_mismatch():
    with make_client() as client:
        response = client.post(
            "/api/v1/resumes",
            files={"file": ("resume.pdf", io.BytesIO(b"this is not a pdf"), "application/pdf")},
            data={"title": "Bad PDF"},
        )
        assert response.status_code == 422
        resumes = client.get("/api/v1/resumes").json()
        assert all(item["original_filename"] != "resume.pdf" for item in resumes["items"])


def test_resume_docx_tables_are_extracted():
    from docx import Document

    document = Document()
    document.add_paragraph("Alex Rivera")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Skills"
    table.cell(0, 1).text = "Python, SQL"
    buffer = io.BytesIO()
    document.save(buffer)
    buffer.seek(0)

    with make_client() as client:
        response = client.post(
            "/api/v1/resumes",
            files={"file": ("resume.docx", buffer, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            data={"title": "DOCX Resume"},
        )
        assert response.status_code == 201
        resume = response.json()
        detail = client.get(f"/api/v1/resumes/{resume['id']}").json()
        assert "Python, SQL" in detail["versions"][0]["content"]


def test_matching_uses_skill_aliases_and_verified_evidence():
    with make_client() as client:
        client.put("/api/v1/profile", json={"full_name": "Alias Tester", "skills": [{"name": "PostgreSQL", "verified": True}]})
        job = client.post("/api/v1/jobs", json={
            "title": "Backend Engineer",
            "company_name": "Alias Co",
            "description": "Postgres-backed APIs.",
            "required_skills": ["postgres"],
            "source_posting_id": "alias-job-1",
        }).json()
        detail = client.get(f"/api/v1/jobs/{job['id']}").json()
        assert "postgresql" in detail["match"]["matched_skills"]
        assert detail["match"]["scoring_version"] == "deterministic-v2"
        assert not any("self-reported" in concern for concern in detail["match"]["concerns"])
