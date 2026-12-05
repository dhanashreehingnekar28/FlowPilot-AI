import json
from pathlib import Path
import shutil
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_current_user, require_roles
from app.database.session import get_db
from app.models.models import UploadedFile, User
from app.schemas.schemas import FilePreviewResponse, UploadedFileOut
from app.services.spreadsheet_service import (
    ALLOWED_EXTENSIONS,
    build_file_metadata_and_preview,
    read_spreadsheet,
)
from app.utils.audit import log_audit

router = APIRouter(prefix="/api/files", tags=["Files"])


def _to_file_out(record: UploadedFile) -> UploadedFileOut:
    return UploadedFileOut(
        id=record.id,
        original_filename=record.original_filename,
        file_type=record.file_type,
        file_size_bytes=record.file_size_bytes,
        sheet_names=json.loads(record.sheet_names_json or "[]"),
        selected_sheet=record.selected_sheet,
        row_count=record.row_count,
        column_count=record.column_count,
        columns=json.loads(record.columns_json or "[]"),
        uploaded_by=record.uploaded_by,
        created_at=record.created_at,
    )


def _ingest_file_on_disk(
    db: Session,
    file_path: Path,
    original_filename: str,
    ext: str,
    file_size: int,
    user_id: int,
) -> UploadedFile:
    file_type = ext.lstrip(".")
    try:
        df, sheet_names, active_sheet = read_spreadsheet(file_path, file_type)
    except Exception as exc:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse spreadsheet: {exc}",
        )

    if df.empty and len(df.columns) == 0:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded spreadsheet is empty.",
        )

    meta = build_file_metadata_and_preview(df)
    record = UploadedFile(
        original_filename=original_filename,
        stored_filename=file_path.name,
        file_path=str(file_path),
        file_type=file_type,
        file_size_bytes=file_size,
        sheet_names_json=json.dumps(sheet_names),
        selected_sheet=active_sheet,
        row_count=meta["row_count"],
        column_count=meta["column_count"],
        columns_json=json.dumps(meta["columns"]),
        uploaded_by=user_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    log_audit(db, user_id, "FILE_UPLOADED", "UploadedFile", str(record.id), original_filename)
    return record


@router.post("/upload", response_model=UploadedFileOut, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is missing.")

    safe_original = Path(file.filename).name
    ext = Path(safe_original).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Only .xlsx and .csv are supported.",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty (0 bytes).")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = settings.UPLOAD_DIR / stored_name
    dest_path.write_bytes(content)

    record = _ingest_file_on_disk(
        db=db,
        file_path=dest_path,
        original_filename=safe_original,
        ext=ext,
        file_size=len(content),
        user_id=current_user.id,
    )
    return _to_file_out(record)


@router.post("/load-sample/{sample_name}", response_model=UploadedFileOut, status_code=status.HTTP_201_CREATED)
def load_sample_dataset(
    sample_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    allowed_samples = {
        "attendance": "employee_attendance_sample.csv",
        "inventory": "inventory_sample.xlsx",
    }
    if sample_name not in allowed_samples:
        raise HTTPException(status_code=404, detail="Sample dataset not found.")

    src_path = settings.SAMPLE_DATA_DIR / allowed_samples[sample_name]
    if not src_path.exists():
        raise HTTPException(status_code=404, detail="Sample dataset file is missing on server.")

    ext = src_path.suffix.lower()
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = settings.UPLOAD_DIR / stored_name
    shutil.copy2(src_path, dest_path)

    record = _ingest_file_on_disk(
        db=db,
        file_path=dest_path,
        original_filename=src_path.name,
        ext=ext,
        file_size=dest_path.stat().st_size,
        user_id=current_user.id,
    )
    return _to_file_out(record)


@router.get("", response_model=List[UploadedFileOut])
def list_files(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    records = db.query(UploadedFile).order_by(UploadedFile.created_at.desc()).all()
    return [_to_file_out(r) for r in records]


@router.get("/{file_id}/preview", response_model=FilePreviewResponse)
def preview_file(
    file_id: int,
    sheet: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    record = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="File not found.")

    file_path = Path(record.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk.")

    df, sheet_names, active_sheet = read_spreadsheet(
        file_path, record.file_type, sheet_name=sheet or record.selected_sheet
    )
    meta = build_file_metadata_and_preview(df)

    if sheet and sheet != record.selected_sheet and sheet in sheet_names:
        record.selected_sheet = active_sheet
        record.row_count = meta["row_count"]
        record.column_count = meta["column_count"]
        record.columns_json = json.dumps(meta["columns"])
        db.commit()
        db.refresh(record)

    return FilePreviewResponse(
        file=_to_file_out(record),
        missing_value_counts=meta["missing_value_counts"],
        duplicate_row_count=meta["duplicate_row_count"],
        preview_rows=meta["preview_rows"],
    )


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "OPERATOR")),
):
    record = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="File not found.")

    Path(record.file_path).unlink(missing_ok=True)
    db.delete(record)
    db.commit()
    log_audit(db, current_user.id, "FILE_DELETED", "UploadedFile", str(file_id), record.original_filename)
    return None
