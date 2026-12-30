from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import UserProfile


class ProfileRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_profile(self) -> UserProfile | None:
        return self.db.scalars(select(UserProfile).order_by(UserProfile.id)).first()

    def get_or_create(self) -> UserProfile:
        profile = self.get_profile()
        if profile is None:
            profile = UserProfile()
            self.db.add(profile)
            self.db.flush()
        return profile
