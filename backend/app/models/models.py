from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database.session import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="OPERATOR")  # ADMIN, OPERATOR, REVIEWER
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), unique=True, nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)  # xlsx, csv
    file_size_bytes = Column(Integer, nullable=False)
    sheet_names_json = Column(Text, default="[]")
    selected_sheet = Column(String(255), nullable=True)
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    columns_json = Column(Text, default="[]")
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    uploader = relationship("User")
    jobs = relationship("ProcessingJob", back_populates="file", cascade="all, delete-orphan")


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("uploaded_files.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(50), default="Uploaded", nullable=False)
    domain = Column(String(100), default="general", nullable=False)
    enable_ml = Column(Boolean, default=True, nullable=False)
    ml_contamination = Column(Float, default=0.05, nullable=False)
    selected_sheet = Column(String(255), nullable=True)
    current_stage = Column(String(100), default="Initialized")
    stage_results_json = Column(Text, default="{}")
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    file = relationship("UploadedFile", back_populates="jobs")
    user = relationship("User")
    validation_result = relationship(
        "ValidationResult", back_populates="job", uselist=False, cascade="all, delete-orphan"
    )
    exceptions = relationship(
        "ExceptionRecord", back_populates="job", cascade="all, delete-orphan"
    )
    report = relationship(
        "GeneratedReport", back_populates="job", uselist=False, cascade="all, delete-orphan"
    )


class ValidationResult(Base):
    __tablename__ = "validation_results"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("processing_jobs.id"), unique=True, nullable=False)
    total_rows = Column(Integer, default=0)
    total_columns = Column(Integer, default=0)
    normal_records = Column(Integer, default=0)
    flagged_records = Column(Integer, default=0)
    missing_values_count = Column(Integer, default=0)
    duplicate_rows_count = Column(Integer, default=0)
    ml_anomalies_count = Column(Integer, default=0)
    ml_skipped_reason = Column(Text, nullable=True)
    summary_json = Column(Text, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    job = relationship("ProcessingJob", back_populates="validation_result")


class ExceptionRecord(Base):
    __tablename__ = "exceptions"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("processing_jobs.id"), nullable=False, index=True)
    row_number = Column(Integer, nullable=True)
    column_name = Column(String(255), nullable=True)
    actual_value = Column(Text, nullable=True)
    exception_type = Column(String(100), nullable=False, index=True)
    category = Column(String(100), nullable=False, default="Data Quality")
    severity = Column(String(30), nullable=False, index=True)  # Critical, High, Medium, Low, Informational
    explanation = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    review_status = Column(String(30), default="Pending", nullable=False)  # Pending, Reviewed, Dismissed
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    is_ml_anomaly = Column(Boolean, default=False, nullable=False)
    anomaly_score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    job = relationship("ProcessingJob", back_populates="exceptions")
    reviewer = relationship("User")


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("processing_jobs.id"), unique=True, nullable=False)
    file_id = Column(Integer, ForeignKey("uploaded_files.id"), nullable=False)
    status_note_concise = Column(Text, nullable=False)
    status_note_detailed = Column(Text, nullable=False)
    recommended_actions_json = Column(Text, default="[]")
    status = Column(String(30), default="Pending Approval", nullable=False)  # Pending Approval, Approved, Rejected
    processed_excel_path = Column(String(500), nullable=True)
    exception_excel_path = Column(String(500), nullable=True)
    summary_pdf_path = Column(String(500), nullable=True)
    detailed_pdf_path = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    job = relationship("ProcessingJob", back_populates="report")
    file = relationship("UploadedFile")
    approvals = relationship("ApprovalRecord", back_populates="report", cascade="all, delete-orphan")


class ApprovalRecord(Base):
    __tablename__ = "approval_records"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("generated_reports.id"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(30), nullable=False)  # Approved, Rejected
    edited_status_note = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    report = relationship("GeneratedReport", back_populates="approvals")
    reviewer = relationship("User")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(100), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    user = relationship("User")


class ValidationRule(Base):
    __tablename__ = "validation_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    domain = Column(String(100), default="general", nullable=False)
    column_name = Column(String(255), nullable=False)
    rule_type = Column(String(50), nullable=False)  # required, min_max, unique, allowed_values, regex
    parameters_json = Column(Text, default="{}")
    severity = Column(String(30), default="High", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
