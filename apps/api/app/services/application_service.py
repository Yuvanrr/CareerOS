from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models import Application, ApplicationStatus, FollowUp, Interview, Job, ResumeVersion
from app.repositories import ApplicationRepository, JobRepository, ProfileRepository
from app.schemas.applications import (
    ApplicationActivityIn,
    ApplicationDetailOut,
    ApplicationIn,
    ApplicationOut,
    ApplicationUpdate,
    FollowUpIn,
    InterviewIn,
    KanbanResponse,
)

KANBAN_ORDER = [status.value for status in ApplicationStatus if status != ApplicationStatus.ARCHIVED]


def _profile_id(db: Session) -> int | None:
    profile = ProfileRepository(db).get_profile()
    return profile.id if profile else None


def _detail(app: Application) -> ApplicationDetailOut:
    return ApplicationDetailOut.model_validate(app)


def _validate_resume_version(db: Session, version_id: int | None) -> None:
    if version_id is not None and db.get(ResumeVersion, version_id) is None:
        raise NotFoundError("Resume version not found")


def create_application(db: Session, payload: ApplicationIn) -> ApplicationDetailOut:
    repo = ApplicationRepository(db)
    job = None
    if payload.job_id:
        job = JobRepository(db).get(payload.job_id)
        if job is None:
            raise NotFoundError("Job not found")
    title = payload.title or (job.title if job else None)
    company_name = payload.company_name or (job.company_name if job else None)
    if not title or not company_name:
        raise ValidationError("title and company_name are required when job_id is not provided")
    _validate_resume_version(db, payload.resume_version_id)
    app = Application(
        job_id=job.id if job else None,
        profile_id=_profile_id(db),
        company_id=job.company_id if job else None,
        resume_version_id=payload.resume_version_id,
        title=title,
        company_name=company_name,
        status=payload.status,
        applied_at=payload.applied_at or (date.today() if payload.status == ApplicationStatus.APPLIED.value else None),
        source_url=payload.source_url or (job.application_url if job else None),
        recruiter_name=payload.recruiter_name,
        recruiter_email=payload.recruiter_email,
        notes=payload.notes,
    )
    repo.add(app)
    repo.add_activity(app.id, "created", f"Application created for {app.title} at {app.company_name}")
    repo.commit()
    return _detail(repo.get(app.id))


def list_applications(db: Session, *, q=None, status=None, company=None, include_archived=False, page=1, page_size=50):
    repo = ApplicationRepository(db)
    items, total = repo.list(q=q, status=status, company=company, include_archived=include_archived, offset=(page - 1) * page_size, limit=page_size)
    return [ApplicationOut.model_validate(item) for item in items], total


def get_application(db: Session, application_id: int) -> ApplicationDetailOut:
    app = ApplicationRepository(db).get(application_id)
    if app is None:
        raise NotFoundError("Application not found")
    return _detail(app)


def update_application(db: Session, application_id: int, payload: ApplicationUpdate) -> ApplicationDetailOut:
    repo = ApplicationRepository(db)
    app = repo.get(application_id)
    if app is None:
        raise NotFoundError("Application not found")
    data = payload.model_dump(exclude_unset=True)
    _validate_resume_version(db, data.get("resume_version_id"))
    old_status = app.status
    new_status = data.get("status")
    if old_status in {ApplicationStatus.REJECTED.value, ApplicationStatus.WITHDRAWN.value} and new_status and new_status not in {ApplicationStatus.ARCHIVED.value, old_status}:
        raise ValidationError("Rejected or withdrawn applications cannot be moved back into the active pipeline")
    for key, value in data.items():
        setattr(app, key, value)
    if "status" in data and data["status"] != old_status:
        repo.add_activity(app.id, "status_change", f"Status changed from {old_status} to {data['status']}")
    if app.status == ApplicationStatus.APPLIED.value and app.applied_at is None:
        app.applied_at = date.today()
    if app.status == ApplicationStatus.REJECTED.value and app.rejection_reason is None:
        app.rejection_reason = "Not provided"
    if app.status == ApplicationStatus.ARCHIVED.value:
        app.archived = True
    repo.commit()
    return _detail(repo.get(application_id))


def add_activity(db: Session, application_id: int, payload: ApplicationActivityIn):
    repo = ApplicationRepository(db)
    if repo.get(application_id) is None:
        raise NotFoundError("Application not found")
    repo.add_activity(application_id, payload.activity_type, payload.message)
    repo.commit()
    return repo.get(application_id)


def add_interview(db: Session, application_id: int, payload: InterviewIn) -> ApplicationDetailOut:
    app = ApplicationRepository(db).get(application_id)
    if app is None:
        raise NotFoundError("Application not found")
    db.add(Interview(application_id=app.id, interview_type=payload.interview_type, scheduled_at=payload.scheduled_at, status=payload.status, notes=payload.notes))
    ApplicationRepository(db).add_activity(app.id, "interview", f"Interview scheduled: {payload.interview_type or 'interview'}")
    db.commit()
    return _detail(ApplicationRepository(db).get(application_id))


def add_followup(db: Session, application_id: int, payload: FollowUpIn) -> ApplicationDetailOut:
    app = ApplicationRepository(db).get(application_id)
    if app is None:
        raise NotFoundError("Application not found")
    db.add(FollowUp(application_id=app.id, due_at=payload.due_at, note=payload.note, status=payload.status))
    ApplicationRepository(db).add_activity(app.id, "followup", f"Follow-up scheduled for {payload.due_at.isoformat()}")
    db.commit()
    return _detail(ApplicationRepository(db).get(application_id))


def kanban(db: Session) -> KanbanResponse:
    repo = ApplicationRepository(db)
    items, _ = repo.list(include_archived=False, offset=0, limit=500)
    columns = []
    for status in KANBAN_ORDER:
        columns.append({"status": status, "applications": [ApplicationOut.model_validate(app) for app in items if app.status == status]})
    return KanbanResponse(columns=columns)
