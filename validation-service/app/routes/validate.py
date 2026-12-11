from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.models import Validation
from ..models.schemas import StatsOut, ValidateRequest, ValidateResponse, ValidationOut
from ..validator import validate_ticket

router = APIRouter(tags=["validation"])


@router.post("/validate", response_model=ValidateResponse)
def validate(payload: ValidateRequest, db: Session = Depends(get_db)):
    """Scan a ticket: VALID (passenger can board) or INVALID (with the reason). A ticket can be accepted only once."""
    return validate_ticket(db, payload.ticket_id)


@router.get("/validations", response_model=list[ValidationOut])
def list_validations(limit: int = 200, db: Session = Depends(get_db)):
    """Validation history, newest first (used by the admin page)."""
    stmt = select(Validation).order_by(Validation.id.desc()).limit(min(max(limit, 1), 2000))
    return db.scalars(stmt).all()


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db)):
    """Number of validations, used for monitoring."""
    rows = db.execute(select(Validation.result, Validation.reason, func.count()).group_by(Validation.result, Validation.reason)).all()
    valid = sum(c for res, _, c in rows if res == "VALID")
    invalid = sum(c for res, _, c in rows if res == "INVALID")
    by_reason = {}
    for _, reason, c in rows:
        by_reason[reason] = by_reason.get(reason, 0) + c
    return StatsOut(total=valid + invalid, valid=valid, invalid=invalid, by_reason=by_reason)
