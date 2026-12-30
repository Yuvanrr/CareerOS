from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Resume, ResumeVersion


class ResumeRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, resume_id: int) -> Resume | None:
        return self.db.scalars(
            select(Resume).where(Resume.id == resume_id).options(selectinload(Resume.versions))
        ).first()

    def get_version(self, version_id: int) -> ResumeVersion | None:
        return self.db.get(ResumeVersion, version_id)

    def list(self, *, offset: int = 0, limit: int = 50) -> tuple[list[Resume], int]:
        total = self.db.scalar(select(func.count(Resume.id))) or 0
        items = list(
            self.db.scalars(
                select(Resume).options(selectinload(Resume.versions)).order_by(Resume.updated_at.desc()).offset(offset).limit(limit)
            ).all()
        )
        return items, int(total)

    def add(self, resume: Resume) -> Resume:
        self.db.add(resume)
        self.db.flush()
        return resume

    def add_version(self, version: ResumeVersion) -> ResumeVersion:
        self.db.add(version)
        self.db.flush()
        return version

    def delete(self, resume: Resume) -> None:
        self.db.delete(resume)
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()
