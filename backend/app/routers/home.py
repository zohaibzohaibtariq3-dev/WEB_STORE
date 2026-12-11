from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.content import HomeOut, HomeStats
from app.services import home_service as svc

router = APIRouter(prefix="/home", tags=["Homepage"])


@router.get("", response_model=HomeOut,
            summary="Everything the homepage needs, straight from the database (empty lists when there is no data)")
def homepage(limit: int = Query(8, ge=1, le=24), db: Session = Depends(get_db)):
    return svc.home(db, product_limit=limit)


@router.get("/stats", response_model=HomeStats, summary="Customer / product / brand / review counts")
def stats(db: Session = Depends(get_db)):
    return svc.stats(db)
