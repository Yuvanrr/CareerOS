from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Company


class CompanyRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, company_id: int) -> Company | None:
        return self.db.scalars(select(Company).where(Company.id == company_id).options(selectinload(Company.jobs), selectinload(Company.applications))).first()

    def get_by_name(self, name: str) -> Company | None:
        return self.db.scalars(select(Company).where(Company.name.ilike(name))).first()

    def list(self, *, q: str | None = None, offset: int = 0, limit: int = 50) -> tuple[list[Company], int]:
        stmt = select(Company).options(selectinload(Company.jobs), selectinload(Company.applications))
        count_stmt = select(func.count(Company.id))
        if q:
            like = f"%{q}%"
            stmt = stmt.where(Company.name.ilike(like) | Company.industry.ilike(like))
            count_stmt = count_stmt.where(Company.name.ilike(like) | Company.industry.ilike(like))
        total = self.db.scalar(count_stmt) or 0
        items = list(self.db.scalars(stmt.order_by(Company.name).offset(offset).limit(limit)).all())
        return items, int(total)

    def add(self, company: Company) -> Company:
        self.db.add(company)
        self.db.flush()
        return company

    def commit(self) -> None:
        self.db.commit()
