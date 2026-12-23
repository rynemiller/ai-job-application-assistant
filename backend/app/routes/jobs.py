from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlmodel import Session, col, func, select

from app.database import get_session
from app.limiter import limiter
from app.models import AnalysisStatus, Job, JobStatus, Resume, utcnow
from app.schemas import (
    JobCreate,
    JobDetail,
    JobRead,
    JobStats,
    JobUpdate,
    TailoredResume,
)
from app.services.gemini import tailor_bullets
from app.services.jobs import run_fit_analysis
from app.services.retrieval import find_relevant_chunks

router = APIRouter(prefix="/jobs", tags=["jobs"])


def get_job_or_404(session: Session, job_id: int) -> Job:
    job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("", response_model=JobDetail, status_code=202)
@limiter.limit("10/minute")
def create_job(
    request: Request,
    payload: JobCreate,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    if session.get(Resume, payload.resume_id) is None:
        raise HTTPException(status_code=404, detail="Resume not found")

    job = Job(**payload.model_dump())
    session.add(job)
    session.commit()
    session.refresh(job)
    background_tasks.add_task(run_fit_analysis, job.id)
    return job


@router.get("", response_model=list[JobRead])
def list_jobs(status: JobStatus | None = None, session: Session = Depends(get_session)):
    query = select(Job).order_by(col(Job.created_at).desc())
    if status is not None:
        query = query.where(Job.status == status)
    return session.exec(query).all()


@router.get("/stats", response_model=JobStats)
def job_stats(session: Session = Depends(get_session)):
    rows = session.exec(select(Job.status, func.count()).group_by(Job.status)).all()
    average = session.exec(select(func.avg(Job.fit_score))).one()
    by_status = {status.value: count for status, count in rows}
    return JobStats(total=sum(by_status.values()), by_status=by_status, average_fit_score=average)


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: int, session: Session = Depends(get_session)):
    return get_job_or_404(session, job_id)


@router.post("/{job_id}/analyze", response_model=JobDetail, status_code=202)
@limiter.limit("10/minute")
def retry_analysis(
    request: Request,
    job_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    job = get_job_or_404(session, job_id)
    if job.analysis_status == AnalysisStatus.pending:
        raise HTTPException(status_code=409, detail="Analysis already in progress")
    job.analysis_status = AnalysisStatus.pending
    session.add(job)
    session.commit()
    session.refresh(job)
    background_tasks.add_task(run_fit_analysis, job.id)
    return job


@router.patch("/{job_id}", response_model=JobDetail)
def update_job(job_id: int, payload: JobUpdate, session: Session = Depends(get_session)):
    job = get_job_or_404(session, job_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(job, field, value)
    if changes.get("status") == JobStatus.applied and job.applied_at is None:
        job.applied_at = utcnow()
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: int, session: Session = Depends(get_session)):
    job = get_job_or_404(session, job_id)
    session.delete(job)
    session.commit()


@router.post("/{job_id}/tailor", response_model=TailoredResume)
@limiter.limit("10/minute")
def tailor_job(
    request: Request,
    job_id: int,
    regenerate: bool = False,
    session: Session = Depends(get_session),
):
    job = get_job_or_404(session, job_id)
    if job.tailored and not regenerate:
        return job.tailored

    experience = find_relevant_chunks(session, job.resume_id, job.description, k=8)
    result = tailor_bullets(experience, job.description, job.analysis)
    job.tailored = result.model_dump()
    session.add(job)
    session.commit()
    return result