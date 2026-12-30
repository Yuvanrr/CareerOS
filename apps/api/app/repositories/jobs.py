from datetime import date, datetime

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Job, JobMatch, JobSkill


class JobRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, job_id: int) -> Job | None:
        return self.db.scalars(
            select(Job).where(Job.id == job_id).options(selectinload(Job.skill_links), selectinload(Job.matches))
        ).first()

    def get_by_source(self, source: str, source_posting_id: str | None) -> Job | None:
        if not source_posting_id:
            return None
        return self.db.scalars(select(Job).where(Job.source == source, Job.source_posting_id == source_posting_id)).first()

    def list(
        self,
        *,
        q: str | None = None,
        company: str | None = None,
        location: str | None = None,
        status: str | None = None,
        source: str | None = None,
        min_score: float | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Job], int]:
        stmt = select(Job).options(selectinload(Job.skill_links), selectinload(Job.matches))
        count_stmt = select(func.count(Job.id))
        filters = []
        if q:
            like = f"%{q}%"
            filters.append(or_(Job.title.ilike(like), Job.company_name.ilike(like), Job.description.ilike(like)))
        if company:
            filters.append(Job.company_name.ilike(f"%{company}%"))
        if location:
            filters.append(Job.location.ilike(f"%{location}%"))
        if status:
            filters.append(Job.status == status)
        if source:
            filters.append(Job.source == source)
        if min_score is not None:
            stmt = stmt.join(JobMatch, JobMatch.job_id == Job.id, isouter=True).where(JobMatch.overall_score >= min_score)
            count_stmt = count_stmt.join(JobMatch, JobMatch.job_id == Job.id, isouter=True).where(JobMatch.overall_score >= min_score)
        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)
        total = self.db.scalar(count_stmt) or 0
        jobs = list(self.db.scalars(stmt.order_by(Job.date_discovered.desc()).offset(offset).limit(limit)).all())
        return jobs, int(total)

    def add(self, job: Job) -> Job:
        self.db.add(job)
        self.db.flush()
        return job

    def add_skill(self, job_id: int, skill_name: str, requirement: str, weight: float = 1.0) -> JobSkill:
        skill = JobSkill(job_id=job_id, skill_name=skill_name.strip(), requirement=requirement, weight=weight)
        self.db.add(skill)
        self.db.flush()
        return skill

    def delete(self, job: Job) -> None:
        self.db.delete(job)
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()
