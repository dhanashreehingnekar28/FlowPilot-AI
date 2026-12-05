from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# Auth & Users
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=6)
    role: str = Field(default="OPERATOR")


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# Files
class UploadedFileOut(BaseModel):
    id: int
    original_filename: str
    file_type: str
    file_size_bytes: int
    sheet_names: List[str] = []
    selected_sheet: Optional[str] = None
    row_count: int
    column_count: int
    columns: List[Dict[str, Any]] = []
    uploaded_by: int
    created_at: datetime


class FilePreviewResponse(BaseModel):
    file: UploadedFileOut
    missing_value_counts: Dict[str, int]
    duplicate_row_count: int
    preview_rows: List[Dict[str, Any]]


# Agent & Processing
class AgentRunRequest(BaseModel):
    domain: str = "general"
    selected_sheet: Optional[str] = None
    enable_ml: bool = True
    ml_contamination: float = Field(default=0.05, ge=0.01, le=0.3)
    column_type_overrides: Optional[Dict[str, str]] = None


class ProcessingJobOut(BaseModel):
    id: int
    file_id: int
    user_id: int
    status: str
    domain: str
    enable_ml: bool
    ml_contamination: float
    selected_sheet: Optional[str] = None
    current_stage: str
    stage_results: Dict[str, Any] = {}
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


# Exceptions
class ExceptionOut(BaseModel):
    id: int
    job_id: int
    row_number: Optional[int] = None
    column_name: Optional[str] = None
    actual_value: Optional[str] = None
    exception_type: str
    category: str
    severity: str
    explanation: str
    recommended_action: str
    review_status: str
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    is_ml_anomaly: bool
    anomaly_score: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ExceptionReviewUpdate(BaseModel):
    review_status: str = Field(..., pattern="^(Pending|Reviewed|Dismissed)$")


# Reports & Approvals
class ReportOut(BaseModel):
    id: int
    job_id: int
    file_id: int
    filename: Optional[str] = None
    status_note_concise: str
    status_note_detailed: str
    recommended_actions: List[str] = []
    status: str
    has_processed_excel: bool = False
    has_exception_excel: bool = False
    has_summary_pdf: bool = False
    has_detailed_pdf: bool = False
    created_at: datetime
    updated_at: datetime


class ApprovalActionRequest(BaseModel):
    edited_status_note: Optional[str] = None
    rejection_reason: Optional[str] = None


# Rules
class ValidationRuleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    domain: str = "general"
    column_name: str
    rule_type: str = Field(..., pattern="^(required|min_max|unique|allowed_values|regex)$")
    parameters: Dict[str, Any] = {}
    severity: str = Field(default="High", pattern="^(Critical|High|Medium|Low|Informational)$")
    is_active: bool = True


class ValidationRuleOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    domain: str
    column_name: str
    rule_type: str
    parameters: Dict[str, Any] = {}
    severity: str
    is_active: bool
    created_at: datetime
