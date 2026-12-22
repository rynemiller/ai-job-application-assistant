from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, col, select

from app.database import get_session
from app.models import Job, JobStatus, Resume
from app.schemas import JobCreate, JobDetail, JobRead
from app.services.gemini import analyze_fit
from app.services.retrieval import find_relevant_chunks

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobDetail, status_code=201)
def create_job(payload: JobCreate, session: Session = Depends(get_session)):
    resume = session.get(Resume, payload.resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")

    evidence = find_relevant_chunks(session, resume.id, payload.description)
    analysis = analyze_fit(resume.content, payload.description, evidence)

    job = Job(
        **payload.model_dump(),
        fit_score=analysis.fit_score,
        analysis=analysis.model_dump(),
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.get("", response_model=list[JobRead])
def list_jobs(status: JobStatus | None = None, session: Session = Depends(get_session)):
    query = select(Job).order_by(col(Job.created_at).desc())
    if status is not None:
        query = query.where(Job.status == status)
    return session.exec(query).all()


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: int, session: Session = Depends(get_session)):
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
