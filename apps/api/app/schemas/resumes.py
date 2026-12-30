from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    profile_id: int | None = None
    title: str
    original_filename: str | None = None
    file_type: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    version_count: int = 0


class ResumeVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    version_number: int
    content: str
    format: str
    status: str
    source_job_id: int | None = None
    changes_summary: str | None = None
    ai_generated: bool
    approved: bool
    created_at: datetime


class ResumeDetailOut(ResumeOut):
    versions: list[ResumeVersionOut] = Field(default_factory=list)


class ResumeListResponse(PaginatedResponse[ResumeOut]):
    pass


class ResumeAnalysisOut(BaseModel):
    resume_id: int
    version_id: int | None = None
    ats_score: float
    completeness_score: float
    keyword_score: float
    issues: list[str]
    recommendations: list[str]
    missing_keywords: list[str]
    ai_summary: str | None = None
    ai_available: bool = False


class ResumeOptimizeRequest(BaseModel):
    job_id: int
    base_version_id: int | None = None
    create_draft: bool = True


class ResumeOptimizeResponse(BaseModel):
    resume_id: int
    job_id: int
    draft_version_id: int | None = None
    suggestions: list[str]
    missing_information: list[str]
    preserved_facts: list[str]
    requires_user_approval: bool = True
    ai_available: bool = False
    ai_changes: list[str] = []
    draft_ai_generated: bool = False


class ResumeTailoringPlan(BaseModel):
    professional_summary: str | None = None
    emphasized_skills: list[str] = []
    suggested_sections: list[str] = []
    draft_resume: str | None = None
    missing_information: list[str] = []
    change_explanations: list[str] = []


class ResumeVersionCreate(BaseModel):
    content: str
    format: str = "markdown"
    changes_summary: str | None = None
    source_job_id: int | None = None
    approve: bool = False
