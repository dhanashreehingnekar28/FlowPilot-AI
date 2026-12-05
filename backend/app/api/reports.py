import json
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.models import GeneratedReport, UploadedFile, User
from app.schemas.schemas import ReportOut

router = APIRouter(prefix="/api/reports", tags=["Reports"])


def _to_report_out(r: GeneratedReport, filename: str | None = None) -> ReportOut:
    return ReportOut(
        id=r.id,
        job_id=r.job_id,
        file_id=r.file_id,
        filename=filename or (r.file.original_filename if r.file else None),
        status_note_concise=r.status_note_concise,
        status_note_detailed=r.status_note_detailed,
        recommended_actions=json.loads(r.recommended_actions_json or "[]"),
        status=r.status,
        has_processed_excel=bool(r.processed_excel_path and Path(r.processed_excel_path).exists()),
        has_exception_excel=bool(r.exception_excel_path and Path(r.exception_excel_path).exists()),
        has_summary_pdf=bool(r.summary_pdf_path and Path(r.summary_pdf_path).exists()),
        has_detailed_pdf=bool(r.detailed_pdf_path and Path(r.detailed_pdf_path).exists()),
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


@router.get("", response_model=List[ReportOut])
def list_reports(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    reports = db.query(GeneratedReport).order_by(GeneratedReport.created_at.desc()).all()
    return [_to_report_out(r) for r in reports]


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    return _to_report_out(report)


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    file_kind: str = Query(default="processed_excel", pattern="^(processed_excel|exception_excel|summary_pdf|detailed_pdf)$"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    path_map = {
        "processed_excel": report.processed_excel_path,
        "exception_excel": report.exception_excel_path,
        "summary_pdf": report.summary_pdf_path,
        "detailed_pdf": report.detailed_pdf_path,
    }
    target_path_str = path_map.get(file_kind)
    if not target_path_str:
        raise HTTPException(status_code=404, detail="Requested report file is not available.")

    target_path = Path(target_path_str)
    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Report file missing on disk.")

    media_type = (
        "application/pdf"
        if file_kind.endswith("pdf")
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return FileResponse(path=str(target_path), filename=target_path.name, media_type=media_type)
