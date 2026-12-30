from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CompanyIn(BaseModel):
    name: str
    website: str | None = None
    careers_url: str | None = None
    industry: str | None = None
    size: str | None = None
    overview: str | None = None
    technology_stack: list[str] = Field(default_factory=list)
    verified_info: dict[str, Any] = Field(default_factory=dict)
    inferred_info: dict[str, Any] = Field(default_factory=dict)
    sources: list[str] = Field(default_factory=list)
    application_notes: str | None = None


class CompanyUpdate(BaseModel):
    name: str | None = None
    website: str | None = None
    careers_url: str | None = None
    industry: str | None = None
    size: str | None = None
    overview: str | None = None
    technology_stack: list[str] | None = None
    verified_info: dict[str, Any] | None = None
    inferred_info: dict[str, Any] | None = None
    sources: list[str] | None = None
    application_notes: str | None = None


class CompanyOut(CompanyIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime
    open_jobs: int = 0
    applications_count: int = 0


class CompanyResearchRequest(BaseModel):
    include_ai_summary: bool = True


class CompanyResearchResponse(BaseModel):
    company: CompanyOut
    evidence: dict[str, Any]
    ai_summary: str | None = None
    ai_available: bool = False
