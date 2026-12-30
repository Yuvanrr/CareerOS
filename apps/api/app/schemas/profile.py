from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EducationIn(BaseModel):
    institution: str
    degree: str | None = None
    field: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    grade: str | None = None
    description: str | None = None
    source: str = "user"
    verified: bool = False


class EducationOut(EducationIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ExperienceIn(BaseModel):
    title: str
    company: str | None = None
    location: str | None = None
    employment_type: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False
    description: str | None = None
    achievements: list[str] = Field(default_factory=list)
    source: str = "user"
    verified: bool = False


class ExperienceOut(ExperienceIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ProjectIn(BaseModel):
    name: str
    description: str | None = None
    url: str | None = None
    technologies: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    source: str = "user"
    verified: bool = False


class ProjectOut(ProjectIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SkillIn(BaseModel):
    name: str
    category: str | None = None
    proficiency: str | None = None
    years: float | None = None
    source: str = "user"
    verified: bool = False


class SkillOut(SkillIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class CertificationIn(BaseModel):
    name: str
    issuer: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None
    credential_url: str | None = None
    source: str = "user"
    verified: bool = False


class CertificationOut(CertificationIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ProfileIn(BaseModel):
    full_name: str | None = None
    headline: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    website: str | None = None
    summary: str | None = None
    years_experience: float | None = None
    experience_level: str | None = None
    target_roles: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    employment_preferences: list[str] = Field(default_factory=list)
    relocation: str | None = None
    career_objective: str | None = None
    education: list[EducationIn] = Field(default_factory=list)
    experiences: list[ExperienceIn] = Field(default_factory=list)
    projects: list[ProjectIn] = Field(default_factory=list)
    skills: list[SkillIn] = Field(default_factory=list)
    certifications: list[CertificationIn] = Field(default_factory=list)


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime
    education: list[EducationOut] = Field(default_factory=list)
    experiences: list[ExperienceOut] = Field(default_factory=list)
    projects: list[ProjectOut] = Field(default_factory=list)
    skills: list[SkillOut] = Field(default_factory=list)
    certifications: list[CertificationOut] = Field(default_factory=list)
    unverified_items: int = 0


class ProfileImportRequest(BaseModel):
    source: str = "ai"
    profile: ProfileIn
    confirm: bool = False
