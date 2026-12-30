from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import JobMatch, UserProfile
from app.schemas.common import MessageResponse
from app.schemas.jobs import (
    DiscoverRequest,
    DiscoverResponse,
    ImportUrlRequest,
    JobDetailOut,
    JobImportPreviewResponse,
    JobIn,
    JobListResponse,
    JobMatchOut,
    JobOut,
    JobUpdate,
    MatchListResponse,
)
from app.services import jobs_service, matching_service
from app.repositories import ProfileRepository

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=JobListResponse)
def list_jobs(
    q: str | None = None,
    company: str | None = None,
    location: str | None = None,
    status: str | None = None,
    source: str | None = None,
    min_score: float | None = Query(default=None, ge=0, le=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items, total = jobs_service.list_jobs(db, q=q, company=company, location=location, status=status, source=source, min_score=min_score, page=page, page_size=page_size)
    return JobListResponse(items=[JobOut.model_validate(job) for job in items], total=total, page=page, page_size=page_size, total_pages=(total + page_size - 1) // page_size)


@router.post("", response_model=JobOut, status_code=201)
def create_job(payload: JobIn, db: Session = Depends(get_db)):
    return JobOut.model_validate(jobs_service.create_job(db, payload))


@router.get("/matches", response_model=MatchListResponse)
def list_matches(page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    profile = ProfileRepository(db).get_profile()
    stmt = select(JobMatch).where(JobMatch.profile_id == (profile.id if profile else None)).order_by(JobMatch.overall_score.desc())
    total = db.scalar(select(func.count(JobMatch.id)).where(JobMatch.profile_id == (profile.id if profile else None))) or 0
    items = list(db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all())
    return MatchListResponse(items=[JobMatchOut.model_validate(item) for item in items], total=int(total), page=page, page_size=page_size, total_pages=(int(total) + page_size - 1) // page_size)


@router.post("/discover", response_model=DiscoverResponse)
def discover(payload: DiscoverRequest, db: Session = Depends(get_db)):
    return jobs_service.discover(db, payload)


@router.post("/score-all", response_model=MessageResponse)
def score_all(db: Session = Depends(get_db)):
    count = matching_service.score_all(db)
    return MessageResponse(message=f"Scored {count} jobs")


@router.post("/import-url", response_model=JobOut, status_code=201)
def import_url(payload: ImportUrlRequest, db: Session = Depends(get_db)):
    return JobOut.model_validate(jobs_service.import_url(db, payload))


@router.post("/import-url/preview", response_model=JobImportPreviewResponse)
def preview_import_url(payload: ImportUrlRequest, db: Session = Depends(get_db)):
    return jobs_service.preview_import_url(db, payload)


@router.get("/{job_id}", response_model=JobDetailOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = jobs_service.get_job(db, job_id)
    profile = ProfileRepository(db).get_profile()
    match = db.scalars(select(JobMatch).where(JobMatch.job_id == job.id, JobMatch.profile_id == (profile.id if profile else None))).first()
    out = JobDetailOut.model_validate(job)
    out.match = JobMatchOut.model_validate(match) if match else None
    return out


@router.patch("/{job_id}", response_model=JobOut)
def update_job(job_id: int, payload: JobUpdate, db: Session = Depends(get_db)):
    return JobOut.model_validate(jobs_service.update_job(db, job_id, payload))


@router.delete("/{job_id}", response_model=MessageResponse)
def delete_job(job_id: int, db: Session = Depends(get_db)):
    jobs_service.delete_job(db, job_id)
    return MessageResponse(message="Job deleted")
