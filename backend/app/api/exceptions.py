from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.models import ExceptionRecord, User
from app.schemas.schemas import ExceptionOut, ExceptionReviewUpdate
from app.utils.audit import log_audit

router = APIRouter(prefix="/api/exceptions", tags=["Exceptions"])


@router.get("", response_model=List[ExceptionOut])
def list_exceptions(
    job_id: Optional[int] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    exception_type: Optional[str] = Query(default=None),
    review_status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(ExceptionRecord)
    if job_id is not None:
        query = query.filter(ExceptionRecord.job_id == job_id)
    if severity:
        query = query.filter(ExceptionRecord.severity == severity)
    if exception_type:
        query = query.filter(ExceptionRecord.exception_type.ilike(f"%{exception_type}%"))
    if review_status:
        query = query.filter(ExceptionRecord.review_status == review_status)
    if search:
        like_term = f"%{search}%"
        query = query.filter(
            (ExceptionRecord.explanation.ilike(like_term))
            | (ExceptionRecord.column_name.ilike(like_term))
            | (ExceptionRecord.exception_type.ilike(like_term))
        )
    return query.order_by(ExceptionRecord.id.desc()).limit(500).all()


@router.get("/{exception_id}", response_model=ExceptionOut)
def get_exception(
    exception_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    exc = db.query(ExceptionRecord).filter(ExceptionRecord.id == exception_id).first()
    if not exc:
        raise HTTPException(status_code=404, detail="Exception not found.")
    return exc


@router.patch("/{exception_id}/review", response_model=ExceptionOut)
def update_exception_review(
    exception_id: int,
    payload: ExceptionReviewUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exc = db.query(ExceptionRecord).filter(ExceptionRecord.id == exception_id).first()
    if not exc:
        raise HTTPException(status_code=404, detail="Exception not found.")

    exc.review_status = payload.review_status
    exc.reviewed_by = current_user.id
    exc.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(exc)
    log_audit(
        db,
        current_user.id,
        "EXCEPTION_REVIEWED",
        "ExceptionRecord",
        str(exc.id),
        f"Status: {payload.review_status}",
    )
    return exc
