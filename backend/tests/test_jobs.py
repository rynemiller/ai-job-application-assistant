RESUME = "Software engineer who builds REST APIs in Python and FastAPI. " * 3
JOB = {
    "title": "Backend Engineer",
    "company": "Acme",
    "description": "We are hiring a backend engineer to build APIs. " * 5,
}


def create_resume(client) -> int:
    response = client.post("/resumes", json={"content": RESUME})
    assert response.status_code == 201
    return response.json()["id"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_job_runs_analysis_in_background(client):
    resume_id = create_resume(client)
    response = client.post("/jobs", json={**JOB, "resume_id": resume_id})
    assert response.status_code == 202
    assert response.json()["analysis_status"] == "pending"

    job = client.get(f"/jobs/{response.json()['id']}").json()
    assert job["analysis_status"] == "done"
    assert job["fit_score"] == 82


def test_unknown_resume_returns_404(client):
    response = client.post("/jobs", json={**JOB, "resume_id": 999})
    assert response.status_code == 404


def test_short_description_is_rejected(client):
    resume_id = create_resume(client)
    response = client.post("/jobs", json={**JOB, "description": "too short", "resume_id": resume_id})
    assert response.status_code == 422


def test_failed_analysis_is_recorded(client, monkeypatch):
    def broken(*args):
        raise RuntimeError("Gemini is down")

    monkeypatch.setattr("app.services.jobs.analyze_fit", broken)
    resume_id = create_resume(client)
    job_id = client.post("/jobs", json={**JOB, "resume_id": resume_id}).json()["id"]

    job = client.get(f"/jobs/{job_id}").json()
    assert job["analysis_status"] == "failed"
    assert "Gemini is down" in job["analysis_error"]


def test_applied_at_is_set_once(client):
    resume_id = create_resume(client)
    job_id = client.post("/jobs", json={**JOB, "resume_id": resume_id}).json()["id"]

    first = client.patch(f"/jobs/{job_id}", json={"status": "applied"}).json()
    second = client.patch(f"/jobs/{job_id}", json={"status": "applied", "notes": "Followed up"}).json()
    assert first["applied_at"] is not None
    assert second["applied_at"] == first["applied_at"]
    assert second["notes"] == "Followed up"


def test_stats_route_is_not_shadowed(client):
    assert client.get("/jobs/stats").status_code == 200