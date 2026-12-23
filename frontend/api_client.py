import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
APP_API_KEY = os.getenv("APP_API_KEY", "")
TIMEOUT_SECONDS = 30


class ApiError(Exception):
    pass


def _request(method: str, path: str, timeout: int = TIMEOUT_SECONDS, **kwargs):
    try:
        response = requests.request(
            method,
            f"{BACKEND_URL}{path}",
            timeout=timeout,
            headers={"X-API-Key": APP_API_KEY},
            **kwargs,
        )
    except requests.RequestException as exc:
        raise ApiError("Cannot reach the Job Assistant API. Is the backend running?") from exc

    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise ApiError(f"{response.status_code}: {detail}")
    return response.json() if response.content else None


def upload_resume(filename: str, data: bytes) -> dict:
    return _request("POST", "/resumes/upload", files={"file": (filename, data, "application/pdf")})


def create_job(title: str, company: str, description: str, resume_id: int) -> dict:
    body = {"title": title, "company": company, "description": description, "resume_id": resume_id}
    return _request("POST", "/jobs", json=body)


def list_jobs(status: str | None = None) -> list[dict]:
    return _request("GET", "/jobs", params={"status": status} if status else None)


def get_job(job_id: int) -> dict:
    return _request("GET", f"/jobs/{job_id}")


def update_job(job_id: int, **changes) -> dict:
    return _request("PATCH", f"/jobs/{job_id}", json=changes)


def retry_analysis(job_id: int) -> dict:
    return _request("POST", f"/jobs/{job_id}/analyze")


def tailor(job_id: int, regenerate: bool = False) -> dict:
    return _request("POST", f"/jobs/{job_id}/tailor", params={"regenerate": regenerate}, timeout=90)


def stats() -> dict:
    return _request("GET", "/jobs/stats")