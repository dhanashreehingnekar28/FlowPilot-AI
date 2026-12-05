from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.reports import _to_report_out
from app.core.security import get_current_user, require_roles
from app.database.session import get_db
from app.models.models import ApprovalRecord, GeneratedReport, ProcessingJob, User
from app.schemas.schemas import ApprovalActionRequest, ReportOut
from app.utils.audit import log_audit

router = APIRouter(prefix="/api/approvals", tags=["Approvals"])


@router.get("/pending", response_model=List[ReportOut])
def list_pending_approvals(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    reports = (
        db.query(GeneratedReport)
        .filter(GeneratedReport.status == "Pending Approval")
        .order_by(GeneratedReport.created_at.desc())
        .all()
    )
    return [_to_report_out(r) for r in reports]


@router.post("/{report_id}/approve", response_model=ReportOut)
def approve_report(
    report_id: int,
    payload: ApprovalActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "REVIEWER")),
):
    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    if payload.edited_status_note and payload.edited_status_note.strip():
        report.status_note_concise = payload.edited_status_note.strip()

    report.status = "Approved"
    job = db.query(ProcessingJob).filter(ProcessingJob.id == report.job_id).first()
    if job:
        job.status = "Approved"

    db.add(
        ApprovalRecord(
            report_id=report.id,
            reviewer_id=current_user.id,
            action="Approved",
            edited_status_note=payload.edited_status_note,
        )
    )
    db.commit()
    db.refresh(report)
    log_audit(db, current_user.id, "REPORT_APPROVED", "GeneratedReport", str(report.id))
    return _to_report_out(report)


@router.post("/{report_id}/reject", response_model=ReportOut)
def reject_report(
    report_id: int,
    payload: ApprovalActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "REVIEWER")),
):
    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    if not payload.rejection_reason or not payload.rejection_reason.strip():
        raise HTTPException(status_code=400, detail="Rejection reason is required.")

    report.status = "Rejected"
    job = db.query(ProcessingJob).filter(ProcessingJob.id == report.job_id).first()
    if job:
        job.status = "Rejected"

    db.add(
        ApprovalRecord(
            report_id=report.id,
            reviewer_id=current_user.id,
            action="Rejected",
            edited_status_note=payload.edited_status_note,
            rejection_reason=payload.rejection_reason.strip(),
        )
    )
    db.commit()
    db.refresh(report)
    log_audit(
        db,
        current_user.id,
        "REPORT_REJECTED",
        "GeneratedReport",
        str(report.id),
        payload.rejection_reason.strip(),
    )
    return _to_report_out(report)
