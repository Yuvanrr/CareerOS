from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.profile import ProfileImportRequest, ProfileIn, ProfileOut
from app.services import profile_service

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileOut)
def get_profile(db: Session = Depends(get_db)):
    return profile_service.get_profile(db)


@router.put("", response_model=ProfileOut)
def update_profile(payload: ProfileIn, db: Session = Depends(get_db)):
    return profile_service.upsert_profile(db, payload)


@router.post("/import", response_model=ProfileOut)
def import_profile(payload: ProfileImportRequest, db: Session = Depends(get_db)):
    return profile_service.import_profile(db, payload.profile, confirm=payload.confirm)
