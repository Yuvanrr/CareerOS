from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.companies import CompanyIn, CompanyOut, CompanyResearchRequest, CompanyResearchResponse, CompanyUpdate
from app.services import company_service

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("", response_model=list[CompanyOut])
def list_companies(q: str | None = None, page: int = Query(default=1, ge=1), page_size: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    items, _ = company_service.list_companies(db, q=q, page=page, page_size=page_size)
    return items


@router.post("", response_model=CompanyOut, status_code=201)
def create_company(payload: CompanyIn, db: Session = Depends(get_db)):
    return company_service.create_company(db, payload)


@router.get("/{company_id}", response_model=CompanyOut)
def get_company(company_id: int, db: Session = Depends(get_db)):
    return company_service.get_company(db, company_id)


@router.patch("/{company_id}", response_model=CompanyOut)
def update_company(company_id: int, payload: CompanyUpdate, db: Session = Depends(get_db)):
    return company_service.update_company(db, company_id, payload)


@router.post("/{company_id}/research", response_model=CompanyResearchResponse)
def research_company(company_id: int, payload: CompanyResearchRequest | None = None, db: Session = Depends(get_db)):
    include_ai = payload.include_ai_summary if payload else True
    return company_service.research_company(db, company_id, include_ai_summary=include_ai)
