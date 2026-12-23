from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import JobStatus, AnalysisStatus


class ResumeCreate(BaseModel):
    content: str = Field(min_length=50, description="Plain-text resume")
    filename: str | None = None


class ResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str | None
    created_at: datetime


class FitAnalysis(BaseModel):
    fit_score: int
    summary: str
    matched_skills: list[str]
    missing_skills: list[str]
    strengths: list[str]
    suggestions: list[str]
    evidence: list[str]

    @field_validator("fit_score")
    @classmethod
    def score_in_range(cls, value: int) -> int:
        if not 0 <= value <= 100:
            raise ValueError("fit_score must be between 0 and 100")
        return value


class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=100)
    resume_id: int


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: str
    status: JobStatus
    fit_score: int | None
    created_at: datetime
    analysis_status: AnalysisStatus


class JobDetail(JobRead):
    description: str
    analysis: FitAnalysis | None
    notes: str | None
    applied_at: datetime | None
    analysis_error: str | None


class JobUpdate(BaseModel):
    status: JobStatus | None = None
    notes: str | None = Field(default=None, max_length=5000)


class BulletRewrite(BaseModel):
    original: str
    rewritten: str
    reason: str


class TailoredResume(BaseModel):
    bullets: list[BulletRewrite]
    keywords_to_add: list[str]


class JobStats(BaseModel):
    total: int
    by_status: dict[str, int]
    average_fit_score: float | None

