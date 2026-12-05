from collections import Counter
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.models import (
    AuditLog,
    ExceptionRecord,
    GeneratedReport,
    ProcessingJob,
    UploadedFile,
    User,
    ValidationResult,
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Dict[str, Any]:
    total_files = db.query(UploadedFile).count()
    jobs = db.query(ProcessingJob).all()
    val_results = db.query(ValidationResult).all()
    exceptions = db.query(ExceptionRecord).all()
    pending_approvals = (
        db.query(GeneratedReport).filter(GeneratedReport.status == "Pending Approval").count()
    )

    total_records_analyzed = sum(v.total_rows for v in val_results)
    exceptions_detected = len(exceptions)
    critical_exceptions = sum(1 for e in exceptions if e.severity == "Critical")

    completed_jobs = sum(1 for j in jobs if j.status != "Failed")
    success_rate = round((completed_jobs / len(jobs)) * 100, 1) if jobs else 100.0

    severity_dist = Counter(e.severity for e in exceptions)
    category_dist = Counter(e.category for e in exceptions)

    # Processing activity grouped by date
    date_counts: Dict[str, int] = {}
    for j in jobs:
        day = j.created_at.strftime("%Y-%m-%d")
        date_counts[day] = date_counts.get(day, 0) + 1
    activity_series = [
        {"date": d, "jobs": c} for d, c in sorted(date_counts.items())
    ]

    return {
        "cards": {
            "total_files_processed": total_files,
            "total_records_analyzed": total_records_analyzed,
            "exceptions_detected": exceptions_detected,
            "critical_exceptions": critical_exceptions,
            "pending_approvals": pending_approvals,
            "processing_success_rate": success_rate,
        },
        "exception_distribution": [
            {"name": k, "value": v} for k, v in severity_dist.items()
        ],
        "exception_categories": [
            {"category": k, "count": v} for k, v in category_dist.most_common(6)
        ],
        "processing_activity": activity_series,
    }


@router.get("/activity")
def get_recent_activity(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(25).all()
    return [
        {
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
