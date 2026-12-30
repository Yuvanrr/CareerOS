from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Application, ApplicationActivity, FollowUp, Interview


class ApplicationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, application_id: int) -> Application | None:
        return self.db.scalars(
            select(Application)
            .where(Application.id == application_id)
            .options(selectinload(Application.activities), selectinload(Application.interviews), selectinload(Application.followups))
        ).first()

    def list(
        self,
        *,
        q: str | None = None,
        status: str | None = None,
        company: str | None = None,
        include_archived: bool = False,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Application], int]:
        stmt = select(Application).options(selectinload(Application.activities), selectinload(Application.followups))
        count_stmt = select(func.count(Application.id))
        filters = []
        if not include_archived:
            filters.append(Application.archived.is_(False))
        if q:
            like = f"%{q}%"
            filters.append(or_(Application.title.ilike(like), Application.company_name.ilike(like), Application.notes.ilike(like)))
        if status:
            filters.append(Application.status == status)
        if company:
            filters.append(Application.company_name.ilike(f"%{company}%"))
        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)
        total = self.db.scalar(count_stmt) or 0
        items = list(self.db.scalars(stmt.order_by(Application.updated_at.desc()).offset(offset).limit(limit)).all())
        return items, int(total)

    def add(self, application: Application) -> Application:
        self.db.add(application)
        self.db.flush()
        return application

    def add_activity(self, application_id: int, activity_type: str, message: str) -> ApplicationActivity:
        activity = ApplicationActivity(application_id=application_id, activity_type=activity_type, message=message)
        self.db.add(activity)
        self.db.flush()
        return activity

    def commit(self) -> None:
        self.db.commit()
