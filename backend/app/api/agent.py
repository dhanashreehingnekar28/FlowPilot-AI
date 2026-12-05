import json
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.orchestrator import AgentOrchestrator
from app.core.security import get_current_user, require_roles
from app.database.session import get_db
from app.models.models import ExceptionRecord, GeneratedReport, ProcessingJob, UploadedFile, User, ValidationResult
from app.schemas.schemas import AgentRunRequest, ProcessingJobOut

router = APIRouter(prefix="/api/agent", tags=["AI Agent"])


def _to_job_out(job: ProcessingJob) -> ProcessingJobOut:
    return ProcessingJobOut(
        id=job.id,
        file_id=job.file_id,
        user_id=job.user_id,
        status=job.status,
        domain=job.domain,
        enable_ml=job.enable_ml,
        ml_contamination=job.ml_contamination,
        selected_sheet=job.selected_sheet,
        current_stage=job.current_stage or "",
        stage_results=json.loads(job.stage_results_json or "{}"),
        error_message=job.error_message,
        started_at=job.started_at,
        completed_at=job.completed_at,
        created_at=job.created_at,
    )


@router.post("/run/{file_id}", response_model=ProcessingJobOut)
def run_agent(
    file_id: int,
    payload: AgentRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    file_record = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=404, detail="Uploaded file not found.")

    job = ProcessingJob(
        file_id=file_record.id,
        user_id=current_user.id,
        status="Uploaded",
        domain=payload.domain,
        enable_ml=payload.enable_ml,
        ml_contamination=payload.ml_contamination,
        selected_sheet=payload.selected_sheet or file_record.selected_sheet,
        current_stage="Initialized",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    orchestrator = AgentOrchestrator()
    job = orchestrator.execute_pipeline(
        db=db,
        job=job,
        file_record=file_record,
        column_type_overrides=payload.column_type_overrides,
    )
    return _to_job_out(job)


@router.get("/jobs", response_model=List[ProcessingJobOut])
def list_jobs(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    jobs = db.query(ProcessingJob).order_by(ProcessingJob.created_at.desc()).limit(50).all()
    return [_to_job_out(j) for j in jobs]


@router.get("/status/{job_id}", response_model=ProcessingJobOut)
def get_job_status(
    job_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Processing job not found.")
    return _to_job_out(job)


@router.get("/results/{job_id}")
def get_job_results(
    job_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Dict[str, Any]:
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Processing job not found.")

    val_res = db.query(ValidationResult).filter(ValidationResult.job_id == job_id).first()
    exceptions = db.query(ExceptionRecord).filter(ExceptionRecord.job_id == job_id).all()
    report = db.query(GeneratedReport).filter(GeneratedReport.job_id == job_id).first()

    return {
        "job": _to_job_out(job),
        "validation_result": {
            "total_rows": val_res.total_rows if val_res else 0,
            "total_columns": val_res.total_columns if val_res else 0,
            "normal_records": val_res.normal_records if val_res else 0,
            "flagged_records": val_res.flagged_records if val_res else 0,
            "missing_values_count": val_res.missing_values_count if val_res else 0,
            "duplicate_rows_count": val_res.duplicate_rows_count if val_res else 0,
            "ml_anomalies_count": val_res.ml_anomalies_count if val_res else 0,
            "ml_skipped_reason": val_res.ml_skipped_reason if val_res else None,
        },
        "exceptions_count": len(exceptions),
        "report_id": report.id if report else None,
        "report_status": report.status if report else None,
        "status_note_concise": report.status_note_concise if report else None,
        "status_note_detailed": report.status_note_detailed if report else None,
    }
