import logging

from sqlmodel import Session

from app.database import engine
from app.models import AnalysisStatus, Job, Resume
from app.services.gemini import analyze_fit
from app.services.retrieval import find_relevant_chunks

logger = logging.getLogger(__name__)


def run_fit_analysis(job_id: int) -> None:
    with Session(engine) as session:
        job = session.get(Job, job_id)
        if job is None:
            return
        resume = session.get(Resume, job.resume_id)

        try:
            evidence = find_relevant_chunks(session, resume.id, job.description)
            analysis = analyze_fit(resume.content, job.description, evidence)
            job.analysis = analysis.model_dump()
            job.fit_score = analysis.fit_score
            job.analysis_status = AnalysisStatus.done
            job.analysis_error = None
        except Exception as exc:
            logger.exception("Analysis failed for job %s", job_id)
            job.analysis_status = AnalysisStatus.failed
            job.analysis_error = str(exc)[:500]

        session.add(job)
        session.commit()