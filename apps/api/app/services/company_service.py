from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Application, Company, Job
from app.repositories import CompanyRepository
from app.schemas.companies import CompanyIn, CompanyOut, CompanyResearchResponse, CompanyUpdate
from app.services import ai_service


def _out(company: Company) -> CompanyOut:
    out = CompanyOut.model_validate(company)
    out.open_jobs = sum(1 for job in company.jobs if job.status not in {"closed", "expired"})
    out.applications_count = len(company.applications or [])
    return out


def list_companies(db: Session, *, q=None, page=1, page_size=50):
    repo = CompanyRepository(db)
    items, total = repo.list(q=q, offset=(page - 1) * page_size, limit=page_size)
    return [_out(item) for item in items], total


def get_company(db: Session, company_id: int) -> CompanyOut:
    company = CompanyRepository(db).get(company_id)
    if company is None:
        raise NotFoundError("Company not found")
    return _out(company)


def create_company(db: Session, payload: CompanyIn) -> CompanyOut:
    repo = CompanyRepository(db)
    if repo.get_by_name(payload.name):
        raise ConflictError("Company already exists")
    company = Company(**payload.model_dump())
    repo.add(company)
    repo.commit()
    return _out(repo.get(company.id))


def update_company(db: Session, company_id: int, payload: CompanyUpdate) -> CompanyOut:
    repo = CompanyRepository(db)
    company = repo.get(company_id)
    if company is None:
        raise NotFoundError("Company not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(company, key, value)
    repo.commit()
    return _out(repo.get(company_id))


def research_company(db: Session, company_id: int, *, include_ai_summary: bool = True) -> CompanyResearchResponse:
    company = CompanyRepository(db).get(company_id)
    if company is None:
        raise NotFoundError("Company not found")
    jobs = [job.title for job in company.jobs]
    evidence = {
        "verified_info": company.verified_info or {},
        "inferred_info": company.inferred_info or {},
        "sources": company.sources or [],
        "open_jobs": jobs,
        "applications_count": len(company.applications or []),
        "notes": company.application_notes,
    }
    ai_summary = None
    ai_available = False
    if include_ai_summary:
        prompt = (
            "Summarize only the provided CareerOS company evidence. Do not invent culture, salary, interview process, or employee experiences. "
            "If evidence is sparse, say what is missing.\n\n"
            f"Company: {company.name}\nEvidence: {evidence}"
        )
        ai_summary = ai_service.summarize_text(db, prompt, "Return a concise company research summary with explicit uncertainty.")
        ai_available = ai_summary is not None
    return CompanyResearchResponse(company=_out(company), evidence=evidence, ai_summary=ai_summary, ai_available=ai_available)
