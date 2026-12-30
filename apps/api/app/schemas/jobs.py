from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

from app.models.enums import EmploymentType, ExperienceLevel, JobStatus
from app.schemas.common import PaginatedResponse


def _enum_choice(value: str | None, enum_cls, field: str) -> str | None:
    if value is None:
        return value
    normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
    allowed = {item.value for item in enum_cls}
    if normalized not in allowed:
        raise ValueError(f"{field} must be one of: {', '.join(sorted(allowed))}")
    return normalized


class JobSkillIn(BaseModel):
    skill_name: str
    requirement: str = "required"
    weight: float = Field(default=1.0, ge=0.0, le=5.0)


class JobSkillOut(JobSkillIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class JobIn(BaseModel):
    title: str
    company_name: str
    company_id: int | None = None
    location: str | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    description: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    application_url: str | None = None
    source: str = "manual"
    source_posting_id: str | None = None
    status: str = "discovered"
    closing_date: date | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)

    @field_validator("employment_type")
    @classmethod
    def validate_employment_type(cls, value: str | None) -> str | None:
        return _enum_choice(value, EmploymentType, "employment_type")

    @field_validator("experience_level")
    @classmethod
    def validate_experience_level(cls, value: str | None) -> str | None:
        return _enum_choice(value, ExperienceLevel, "experience_level")

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = _enum_choice(value, JobStatus, "status")
        return normalized or "discovered"


class JobUpdate(BaseModel):
    title: str | None = None
    company_name: str | None = None
    company_id: int | None = None
    location: str | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    description: str | None = None
    responsibilities: list[str] | None = None
    qualifications: list[str] | None = None
    application_url: str | None = None
    status: str | None = None
    closing_date: date | None = None
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None

    @field_validator("employment_type")
    @classmethod
    def validate_employment_type(cls, value: str | None) -> str | None:
        return _enum_choice(value, EmploymentType, "employment_type")

    @field_validator("experience_level")
    @classmethod
    def validate_experience_level(cls, value: str | None) -> str | None:
        return _enum_choice(value, ExperienceLevel, "experience_level")

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        return _enum_choice(value, JobStatus, "status")


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company_name: str
    company_id: int | None = None
    location: str | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    description: str
    responsibilities: list[str]
    qualifications: list[str]
    skill_links: list[JobSkillOut] = Field(default_factory=list)
    application_url: str | None = None
    source: str
    source_posting_id: str | None = None
    status: str
    date_discovered: datetime
    closing_date: date | None = None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def required_skills(self) -> list[str]:
        return sorted({link.skill_name for link in self.skill_links if link.requirement == "required"})

    @computed_field
    @property
    def preferred_skills(self) -> list[str]:
        return sorted({link.skill_name for link in self.skill_links if link.requirement == "preferred"})


class JobMatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    profile_id: int | None = None
    overall_score: float
    skill_score: float
    eligibility_score: float
    suitability_score: float
    confidence: float
    matched_skills: list[str]
    missing_required_skills: list[str]
    missing_preferred_skills: list[str]
    relevant_experience: list[str]
    relevant_projects: list[str]
    concerns: list[str]
    recommendations: list[str]
    explanation: str
    scoring_version: str
    ai_model: str | None = None
    job: JobOut | None = None
    created_at: datetime
    updated_at: datetime


class JobDetailOut(JobOut):
    match: JobMatchOut | None = None


class JobListResponse(PaginatedResponse[JobOut]):
    pass


class MatchListResponse(PaginatedResponse[JobMatchOut]):
    pass


class DiscoverRequest(BaseModel):
    query: str | None = None
    company: str | None = None
    location: str | None = None
    sources: list[str] = Field(default_factory=list)
    urls: list[str] = Field(default_factory=list)
    max_results: int = Field(default=25, ge=1, le=100)


class DiscoverResponse(BaseModel):
    discovered: int
    created: int
    duplicates: int
    jobs: list[JobOut]


class ImportUrlRequest(BaseModel):
    url: str
    title: str | None = None
    company_name: str | None = None
    location: str | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    description: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    source_posting_id: str | None = None

    @field_validator("employment_type")
    @classmethod
    def validate_employment_type(cls, value: str | None) -> str | None:
        return _enum_choice(value, EmploymentType, "employment_type")

    @field_validator("experience_level")
    @classmethod
    def validate_experience_level(cls, value: str | None) -> str | None:
        return _enum_choice(value, ExperienceLevel, "experience_level")


class ImportedJobDraft(BaseModel):
    title: str | None = None
    company_name: str | None = None
    location: str | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    description: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    application_url: str | None = None
    notes: list[str] = Field(default_factory=list)


class JobImportPreviewResponse(ImportedJobDraft):
    source_url: str
    fetched_url: str
    content_type: str | None = None
    ai_available: bool = False
    ai_notes: list[str] = Field(default_factory=list)
