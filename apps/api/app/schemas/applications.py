from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


class ApplicationIn(BaseModel):
    job_id: int | None = None
    title: str | None = None
    company_name: str | None = None
    status: str = "interested"
    applied_at: date | None = None
    source_url: str | None = None
    resume_version_id: int | None = None
    recruiter_name: str | None = None
    recruiter_email: str | None = None
    notes: str | None = None


class ApplicationUpdate(BaseModel):
    title: str | None = None
    company_name: str | None = None
    status: str | None = None
    applied_at: date | None = None
    source_url: str | None = None
    resume_version_id: int | None = None
    recruiter_name: str | None = None
    recruiter_email: str | None = None
    notes: str | None = None
    rejection_reason: str | None = None
    archived: bool | None = None


class ApplicationActivityIn(BaseModel):
    activity_type: str = "note"
    message: str


class ApplicationActivityOut(ApplicationActivityIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class InterviewIn(BaseModel):
    interview_type: str | None = None
    scheduled_at: datetime | None = None
    status: str = "scheduled"
    notes: str | None = None


class InterviewOut(InterviewIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class FollowUpIn(BaseModel):
    due_at: datetime
    note: str | None = None
    status: str = "pending"


class FollowUpOut(FollowUpIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int | None = None
    title: str
    company_name: str
    status: str
    applied_at: date | None = None
    source_url: str | None = None
    recruiter_name: str | None = None
    recruiter_email: str | None = None
    notes: str | None = None
    rejection_reason: str | None = None
    archived: bool
    created_at: datetime
    updated_at: datetime


class ApplicationDetailOut(ApplicationOut):
    activities: list[ApplicationActivityOut] = Field(default_factory=list)
    interviews: list[InterviewOut] = Field(default_factory=list)
    followups: list[FollowUpOut] = Field(default_factory=list)


class ApplicationListResponse(PaginatedResponse[ApplicationOut]):
    pass


class KanbanColumn(BaseModel):
    status: str
    applications: list[ApplicationOut]


class KanbanResponse(BaseModel):
    columns: list[KanbanColumn]
