from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.ai import AICompleteRequest, AICompleteResponse, AIModelOut, AIStatusOut
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status", response_model=AIStatusOut)
def get_status(db: Session = Depends(get_db)):
    return ai_service.status(db)


@router.get("/models", response_model=list[AIModelOut])
def get_models(db: Session = Depends(get_db)):
    return ai_service.models(db)


@router.post("/complete", response_model=AICompleteResponse)
def complete(payload: AICompleteRequest, db: Session = Depends(get_db)):
    return ai_service.complete(db, payload)
