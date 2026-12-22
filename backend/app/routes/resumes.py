from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlmodel import Session

from app.database import get_session
from app.models import Resume
from app.schemas import ResumeCreate, ResumeRead
from app.services.chunking import extract_pdf_text
from app.services.retrieval import index_resume

MAX_UPLOAD_BYTES = 5 * 1024 * 1024

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("", response_model=ResumeRead, status_code=201)
def create_resume(payload: ResumeCreate, session: Session = Depends(get_session)):
    resume = Resume(content=payload.content, filename=payload.filename)
    session.add(resume)
    session.commit()
    session.refresh(resume)
    index_resume(session, resume)
    return resume


@router.post("/upload", response_model=ResumeRead, status_code=201)
def upload_resume(file: UploadFile, session: Session = Depends(get_session)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=415, detail="Only PDF files are supported")

    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (5 MB max)")

    text = extract_pdf_text(data)
    if len(text) < 50:
        raise HTTPException(status_code=422, detail="No text found. Is this a scanned image?")

    resume = Resume(filename=file.filename, content=text)
    session.add(resume)
    session.commit()
    session.refresh(resume)
    index_resume(session, resume)
    return resume


@router.get("/{resume_id}", response_model=ResumeRead)
def get_resume(resume_id: int, session: Session = Depends(get_session)):
    resume = session.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume
