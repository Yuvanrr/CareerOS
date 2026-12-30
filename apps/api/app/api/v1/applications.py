from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.applications import (
    ApplicationActivityIn,
    ApplicationDetailOut,
    ApplicationIn,
    ApplicationListResponse,
    ApplicationOut,
    ApplicationUpdate,
    FollowUpIn,
    InterviewIn,
    KanbanResponse,
)
from app.services import application_service

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=ApplicationListResponse)
def list_applications(
    q: str | None = None,
    status: str | None = None,
    company: str | None = None,
    include_archived: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items, total = application_service.list_applications(db, q=q, status=status, company=company, include_archived=include_archived, page=page, page_size=page_size)
    return ApplicationListResponse(items=items, total=total, page=page, page_size=page_size, total_pages=(total + page_size - 1) // page_size)


@router.get("/kanban", response_model=KanbanResponse)
def get_kanban(db: Session = Depends(get_db)):
    return application_service.kanban(db)


@router.post("", response_model=ApplicationDetailOut, status_code=201)
def create_application(payload: ApplicationIn, db: Session = Depends(get_db)):
    return application_service.create_application(db, payload)


@router.get("/{application_id}", response_model=ApplicationDetailOut)
def get_application(application_id: int, db: Session = Depends(get_db)):
    return application_service.get_application(db, application_id)


@router.patch("/{application_id}", response_model=ApplicationDetailOut)
def update_application(application_id: int, payload: ApplicationUpdate, db: Session = Depends(get_db)):
    return application_service.update_application(db, application_id, payload)


@router.post("/{application_id}/activities", response_model=ApplicationDetailOut)
def add_activity(application_id: int, payload: ApplicationActivityIn, db: Session = Depends(get_db)):
    return application_service.add_activity(db, application_id, payload)


@router.post("/{application_id}/interviews", response_model=ApplicationDetailOut)
def add_interview(application_id: int, payload: InterviewIn, db: Session = Depends(get_db)):
    return application_service.add_interview(db, application_id, payload)


@router.post("/{application_id}/followups", response_model=ApplicationDetailOut)
def add_followup(application_id: int, payload: FollowUpIn, db: Session = Depends(get_db)):
    return application_service.add_followup(db, application_id, payload)
