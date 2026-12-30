from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models import Job, JobMatch, JobSkill
from app.plugins import get_registry
from app.plugins.jobs.url_import import UrlImportPlugin
from app.repositories import JobRepository, ProfileRepository
from app.schemas.jobs import DiscoverRequest, DiscoverResponse, ImportUrlRequest, JobIn, JobUpdate
from app.services import matching_service
from app.utils.text import extract_skills, normalize_key, normalize_text, validate_external_url


def _clean_skills(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        skill = normalize_text(value)
        key = normalize_key(skill)
        if skill and key and key not in seen:
            seen.add(key)
            result.append(skill)
    return result


def _find_duplicate(db: Session, *, source: str, source_posting_id: str | None, title: str, company_name: str, location: str | None) -> Job | None:
    repo = JobRepository(db)
    existing = repo.get_by_source(source, source_posting_id)
    if existing:
        return existing
    title_key = normalize_key(title)
    company_key = normalize_key(company_name)
    location_key = normalize_key(location or "")
    for job in db.scalars(select(Job)).all():
        if normalize_key(job.title) == title_key and normalize_key(job.company_name) == company_key and normalize_key(job.location or "") == location_key:
            return job
    return None


def _replace_skills(job: Job, required: list[str], preferred: list[str]) -> None:
    job.skill_links.clear()
    for skill in _clean_skills(required):
        job.skill_links.append(JobSkill(job_id=job.id, skill_name=skill, requirement="required", weight=1.0))
    for skill in _clean_skills(preferred):
        job.skill_links.append(JobSkill(job_id=job.id, skill_name=skill, requirement="preferred", weight=0.7))


def _auto_skills(job_data: dict[str, Any]) -> tuple[list[str], list[str]]:
    text = " ".join([
        str(job_data.get("description") or ""),
        " ".join(job_data.get("responsibilities") or []),
        " ".join(job_data.get("qualifications") or []),
    ])
    explicit_required = set(_clean_skills(job_data.get("required_skills") or []))
    explicit_preferred = set(_clean_skills(job_data.get("preferred_skills") or []))
    extracted = set(extract_skills(text))
    auto = extracted - {normalize_key(s) for s in explicit_required} - {normalize_key(s) for s in explicit_preferred}
    preferred = list(explicit_preferred) + [skill for skill in sorted(auto) if skill not in explicit_preferred]
    return list(explicit_required), preferred


def _job_from_input(db: Session, payload: JobIn | dict[str, Any]) -> Job:
    data = payload.model_dump() if isinstance(payload, JobIn) else dict(payload)
    required, preferred = _auto_skills(data)
    duplicate = _find_duplicate(
        db,
        source=data.get("source") or "manual",
        source_posting_id=data.get("source_posting_id"),
        title=data.get("title") or "",
        company_name=data.get("company_name") or "",
        location=data.get("location"),
    )
    if duplicate:
        raise ConflictError("A matching job posting already exists")
    job = Job(
        title=normalize_text(data.get("title") or "Untitled job"),
        company_name=normalize_text(data.get("company_name") or "Unknown company"),
        company_id=data.get("company_id"),
        location=normalize_text(data.get("location")),
        employment_type=data.get("employment_type"),
        experience_level=data.get("experience_level"),
        salary_min=data.get("salary_min"),
        salary_max=data.get("salary_max"),
        salary_currency=data.get("salary_currency"),
        description=data.get("description") or "",
        responsibilities=data.get("responsibilities") or [],
        qualifications=data.get("qualifications") or [],
        application_url=data.get("application_url"),
        source=data.get("source") or "manual",
        source_posting_id=data.get("source_posting_id"),
        status=data.get("status") or "discovered",
        closing_date=data.get("closing_date"),
        raw_content=data.get("raw_content"),
    )
    db.add(job)
    db.flush()
    _replace_skills(job, required, preferred)
    db.flush()
    matching_service.score_job(db, job, ProfileRepository(db).get_profile())
    db.commit()
    return JobRepository(db).get(job.id)


def create_job(db: Session, payload: JobIn) -> Job:
    return _job_from_input(db, payload)


def list_jobs(db: Session, *, q=None, company=None, location=None, status=None, source=None, min_score=None, page=1, page_size=50):
    repo = JobRepository(db)
    return repo.list(q=q, company=company, location=location, status=status, source=source, min_score=min_score, offset=(page - 1) * page_size, limit=page_size)


def get_job(db: Session, job_id: int) -> Job:
    job = JobRepository(db).get(job_id)
    if job is None:
        raise NotFoundError("Job not found")
    matching_service.score_job(db, job, ProfileRepository(db).get_profile())
    db.commit()
    return JobRepository(db).get(job_id)


def update_job(db: Session, job_id: int, payload: JobUpdate) -> Job:
    repo = JobRepository(db)
    job = repo.get(job_id)
    if job is None:
        raise NotFoundError("Job not found")
    data = payload.model_dump(exclude_unset=True)
    required = data.pop("required_skills", None)
    preferred = data.pop("preferred_skills", None)
    for key, value in data.items():
        setattr(job, key, value)
    if required is not None or preferred is not None:
        current_required = [link.skill_name for link in job.skill_links if link.requirement == "required"]
        current_preferred = [link.skill_name for link in job.skill_links if link.requirement == "preferred"]
        _replace_skills(job, required if required is not None else current_required, preferred if preferred is not None else current_preferred)
    db.commit()
    matching_service.score_job(db, job, ProfileRepository(db).get_profile())
    db.commit()
    return repo.get(job_id)


def delete_job(db: Session, job_id: int) -> None:
    job = JobRepository(db).get(job_id)
    if job is None:
        raise NotFoundError("Job not found")
    JobRepository(db).delete(job)
    db.commit()


def import_url(db: Session, payload: ImportUrlRequest) -> Job:
    validate_external_url(payload.url)
    plugin = get_registry().require("jobs.url_import")
    if not isinstance(plugin, UrlImportPlugin):
        raise ValidationError("URL import plugin is unavailable")
    fetched = plugin.import_url(payload.url)
    data = {
        "title": payload.title or fetched.get("title") or payload.url,
        "company_name": payload.company_name or "Unknown company",
        "location": payload.location,
        "description": payload.description or fetched.get("description") or "",
        "application_url": fetched.get("url") or payload.url,
        "source": "url_import",
        "source_posting_id": payload.source_posting_id or payload.url,
        "required_skills": payload.required_skills,
        "preferred_skills": payload.preferred_skills,
        "raw_content": fetched.get("description"),
    }
    return _job_from_input(db, data)


def discover(db: Session, payload: DiscoverRequest) -> DiscoverResponse:
    created = 0
    duplicates = 0
    imported_jobs = []
    for url in getattr(payload, "urls", []) or []:
        try:
            imported_jobs.append(import_url(db, ImportUrlRequest(url=url)))
            created += 1
        except ConflictError:
            duplicates += 1
        except Exception:
            duplicates += 1
    jobs, _ = list_jobs(db, q=payload.query, company=payload.company, location=payload.location, page=1, page_size=payload.max_results)
    for job in jobs:
        matching_service.score_job(db, job, ProfileRepository(db).get_profile())
    db.commit()
    return DiscoverResponse(discovered=len(jobs) + len(imported_jobs), created=created, duplicates=duplicates, jobs=jobs[: payload.max_results])
