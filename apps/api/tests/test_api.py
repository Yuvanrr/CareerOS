import io
import os
import shutil
from pathlib import Path

_TEST_DATA_DIR = Path(__file__).resolve().parents[1] / ".test-data"
shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)

os.environ["CAREEROS_DATA_DIR"] = str(_TEST_DATA_DIR)
os.environ["CAREEROS_OLLAMA_ENABLED"] = "false"

from fastapi.testclient import TestClient

from app.main import app


def make_client():
    return TestClient(app)


def test_health():
    with make_client() as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert client.get("/api/v1/health").json()["version"] == "v1"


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
        assert client.put("/api/v1/settings/preferences/ui", json={"value": {"theme": "dark"}}).status_code == 200
        export = client.get("/api/v1/settings/export").json()
        assert "profile" in export
