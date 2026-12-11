from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.models import Route
from ..models.schemas import RouteOut

router = APIRouter(tags=["routes"])


@router.get("/routes", response_model=list[RouteOut])
def list_routes(db: Session = Depends(get_db)):
    """All available transport routes."""
    return db.scalars(select(Route).order_by(Route.id)).all()
