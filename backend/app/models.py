from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobStatus(str, Enum):
    saved = "saved"
    applied = "applied"
    interviewing = "interviewing"
    offer = "offer"
    rejected = "rejected"


class AnalysisStatus(str, Enum):
    pending = "pending"
    done = "done"
    failed = "failed"


class Resume(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    filename: str | None = None
    content: str
    created_at: datetime = Field(default_factory=utcnow)


class ResumeChunk(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    resume_id: int = Field(foreign_key="resume.id", index=True)
    text: str
    embedding: list[float] = Field(sa_column=Column(JSON))


class Job(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    company: str
    description: str
    status: JobStatus = Field(default=JobStatus.saved, index=True)
    fit_score: int | None = None
    analysis: dict | None = Field(default=None, sa_column=Column(JSON))
    resume_id: int | None = Field(default=None, foreign_key="resume.id")
    created_at: datetime = Field(default_factory=utcnow)
    notes: str | None = None
    applied_at: datetime | None = None
    tailored: dict | None = Field(default=None, sa_column=Column(JSON))
    analysis_status: AnalysisStatus = Field(default=AnalysisStatus.pending)
    analysis_error: str | None = None