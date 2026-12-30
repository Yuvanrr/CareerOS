from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.settings import DataExportOut, PreferenceIn, PreferenceOut, SettingsOut
from app.services import settings_service

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    return settings_service.get_settings(db)


@router.put("/preferences/{key}", response_model=PreferenceOut)
def set_preference(key: str, payload: PreferenceIn, db: Session = Depends(get_db)):
    return PreferenceOut.model_validate(settings_service.set_preference(db, key, payload.value))


@router.get("/export", response_model=DataExportOut)
def export_data(db: Session = Depends(get_db)):
    return settings_service.export_data(db)


@router.delete("/data")
def delete_data(confirm: bool = Query(default=False), db: Session = Depends(get_db)):
    settings_service.delete_all_data(db, confirm=confirm)
    return {"message": "All CareerOS data deleted"}
