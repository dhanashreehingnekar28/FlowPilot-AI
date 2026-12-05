from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.models import (
    ExceptionRecord,
    GeneratedReport,
    ProcessingJob,
    UploadedFile,
    ValidationResult,
    ValidationRule,
)
from app.services.ml_anomaly_service import detect_statistical_anomalies
from app.services.report_service import generate_reports
from app.services.spreadsheet_service import build_file_metadata_and_preview, read_spreadsheet
from app.services.status_note_service import generate_status_note
from app.services.validation_engine import run_data_validation
from app.utils.audit import log_audit


class SpreadsheetReaderAgent:
    """AGENT 1: Reads uploaded spreadsheets, identifies columns/types, and builds dataset summary."""

    def run(
        self,
        file_record: UploadedFile,
        selected_sheet: Optional[str] = None,
        column_type_overrides: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        df, sheet_names, active_sheet = read_spreadsheet(
            Path(file_record.file_path),
            file_record.file_type,
            sheet_name=selected_sheet or file_record.selected_sheet,
        )
        meta = build_file_metadata_and_preview(df, column_type_overrides=column_type_overrides)
        return {
            "df": df,
            "sheet_names": sheet_names,
            "active_sheet": active_sheet,
            "summary": {
                "row_count": meta["row_count"],
                "column_count": meta["column_count"],
                "columns": meta["columns"],
                "duplicate_row_count": meta["duplicate_row_count"],
            },
        }


class DataValidationAgent:
    """AGENT 2: Checks missing values, duplicates, formats, and configured business rules."""

    def run(
        self,
        df,
        rules: List[ValidationRule],
        column_type_overrides: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        return run_data_validation(df, rules=rules, column_type_overrides=column_type_overrides)


class ExceptionDetectionAgent:
    """AGENT 3: Collects validation results, categorizes exceptions, and assigns severity."""

    def run(self, validation_output: Dict[str, Any]) -> Dict[str, Any]:
        issues = validation_output["issues"]
        severity_counts = Counter(i["severity"] for i in issues)
        category_counts = Counter(i["category"] for i in issues)
        critical_records = sorted(
            {i["row_number"] for i in issues if i["severity"] in ("Critical", "High") and i["row_number"] is not None}
        )
        return {
            "issues": issues,
            "total_rule_exceptions": len(issues),
            "severity_breakdown": dict(severity_counts),
            "category_breakdown": dict(category_counts),
            "critical_row_numbers": critical_records,
        }


class IntelligentAnalysisAgent:
    """AGENT 4: Analyzes exception patterns and optionally runs Isolation Forest anomaly detection."""

    def run(
        self,
        df,
        column_types: Dict[str, str],
        enable_ml: bool,
        contamination: float,
    ) -> Dict[str, Any]:
        if not enable_ml:
            return {
                "executed": False,
                "skipped_reason": "ML anomaly detection was disabled by the user.",
                "anomalies": [],
                "features_used": [],
            }
        return detect_statistical_anomalies(df, column_types=column_types, contamination=contamination)


class StatusNoteGenerationAgent:
    """AGENT 5: Generates concise and detailed status notes grounded strictly in actual findings."""

    def run(
        self,
        filename: str,
        domain: str,
        total_rows: int,
        normal_records: int,
        flagged_records: int,
        all_issues: List[Dict[str, Any]],
        ml_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        return generate_status_note(
            filename=filename,
            domain=domain,
            total_rows=total_rows,
            normal_records=normal_records,
            flagged_records=flagged_records,
            issues=all_issues,
            ml_result=ml_result,
        )


class ReportGenerationAgent:
    """AGENT 6: Generates downloadable Excel and PDF reports."""

    def run(
        self,
        job_id: int,
        filename: str,
        domain: str,
        df,
        all_issues: List[Dict[str, Any]],
        status_note_concise: str,
        status_note_detailed: str,
    ) -> Dict[str, str]:
        return generate_reports(
            job_id=job_id,
            filename=filename,
            domain=domain,
            df=df,
            issues=all_issues,
            status_note_concise=status_note_concise,
            status_note_detailed=status_note_detailed,
            report_status="Pending Approval",
        )


class AgentOrchestrator:
    """
    Central orchestrator that executes the 6 logical Python agent modules sequentially,
    persisting structured results and state transitions in SQLite.
    """

    def __init__(self) -> None:
        self.reader = SpreadsheetReaderAgent()
        self.validator = DataValidationAgent()
        self.exception_detector = ExceptionDetectionAgent()
        self.analyzer = IntelligentAnalysisAgent()
        self.note_generator = StatusNoteGenerationAgent()
        self.report_generator = ReportGenerationAgent()

    def execute_pipeline(
        self,
        db: Session,
        job: ProcessingJob,
        file_record: UploadedFile,
        column_type_overrides: Optional[Dict[str, str]] = None,
    ) -> ProcessingJob:
        stage_results: Dict[str, Any] = {}
        try:
            job.status = "Processing"
            job.started_at = datetime.now(timezone.utc)
            job.current_stage = "Agent 1: Spreadsheet Reader"
            db.commit()

            # Stage 1: Read Spreadsheet
            read_out = self.reader.run(
                file_record,
                selected_sheet=job.selected_sheet,
                column_type_overrides=column_type_overrides,
            )
            df = read_out["df"]
            stage_results["reader"] = read_out["summary"]

            # Stage 2: Data Validation
            job.current_stage = "Agent 2: Data Validation"
            db.commit()
            rules = (
                db.query(ValidationRule)
                .filter(
                    ValidationRule.is_active == True,  # noqa: E712
                    ValidationRule.domain.in_(["general", job.domain]),
                )
                .all()
            )
            val_out = self.validator.run(df, rules=rules, column_type_overrides=column_type_overrides)
            stage_results["validation"] = {
                "missing_values_count": val_out["missing_values_count"],
                "duplicate_rows_count": val_out["duplicate_rows_count"],
                "rules_evaluated": len(rules),
            }

            # Stage 3: Exception Detection
            job.current_stage = "Agent 3: Exception Detection"
            job.status = "Validation Completed"
            db.commit()
            exc_out = self.exception_detector.run(val_out)
            stage_results["exception_detection"] = {
                "total_rule_exceptions": exc_out["total_rule_exceptions"],
                "severity_breakdown": exc_out["severity_breakdown"],
                "category_breakdown": exc_out["category_breakdown"],
            }

            # Stage 4: Intelligent Analysis (ML)
            job.current_stage = "Agent 4: Intelligent Analysis"
            db.commit()
            ml_out = self.analyzer.run(
                df,
                column_types=val_out["column_types"],
                enable_ml=job.enable_ml,
                contamination=job.ml_contamination,
            )
            stage_results["intelligent_analysis"] = {
                "ml_executed": ml_out["executed"],
                "ml_anomalies_count": len(ml_out["anomalies"]),
                "ml_skipped_reason": ml_out.get("skipped_reason"),
                "features_used": ml_out.get("features_used", []),
            }
            job.status = "Analysis Completed"
            db.commit()

            # Combine issues & persist to DB
            all_issues: List[Dict[str, Any]] = []
            for issue in exc_out["issues"]:
                issue_copy = dict(issue)
                issue_copy.setdefault("is_ml_anomaly", False)
                issue_copy.setdefault("anomaly_score", None)
                all_issues.append(issue_copy)
            all_issues.extend(ml_out["anomalies"])

            for issue in all_issues:
                db.add(
                    ExceptionRecord(
                        job_id=job.id,
                        row_number=issue.get("row_number"),
                        column_name=issue.get("column_name"),
                        actual_value=issue.get("actual_value"),
                        exception_type=issue["exception_type"],
                        category=issue.get("category", "Data Quality"),
                        severity=issue["severity"],
                        explanation=issue["explanation"],
                        recommended_action=issue["recommended_action"],
                        is_ml_anomaly=bool(issue.get("is_ml_anomaly", False)),
                        anomaly_score=issue.get("anomaly_score"),
                    )
                )

            flagged_row_numbers = {
                i["row_number"] for i in all_issues if i.get("row_number") is not None
            }
            total_rows = len(df)
            flagged_records = len(flagged_row_numbers)
            normal_records = max(total_rows - flagged_records, 0)

            db.add(
                ValidationResult(
                    job_id=job.id,
                    total_rows=total_rows,
                    total_columns=len(df.columns),
                    normal_records=normal_records,
                    flagged_records=flagged_records,
                    missing_values_count=val_out["missing_values_count"],
                    duplicate_rows_count=val_out["duplicate_rows_count"],
                    ml_anomalies_count=len(ml_out["anomalies"]),
                    ml_skipped_reason=ml_out.get("skipped_reason"),
                    summary_json=json.dumps(stage_results),
                )
            )
            db.commit()

            # Stage 5: Status Note Generation
            job.current_stage = "Agent 5: Status Note Generation"
            db.commit()
            note_out = self.note_generator.run(
                filename=file_record.original_filename,
                domain=job.domain,
                total_rows=total_rows,
                normal_records=normal_records,
                flagged_records=flagged_records,
                all_issues=all_issues,
                ml_result=ml_out,
            )
            stage_results["status_note"] = {
                "concise_preview": note_out["concise"],
                "recommended_actions_count": len(note_out["recommended_actions"]),
            }

            # Stage 6: Report Generation
            job.current_stage = "Agent 6: Report Generation"
            db.commit()
            report_paths = self.report_generator.run(
                job_id=job.id,
                filename=file_record.original_filename,
                domain=job.domain,
                df=df,
                all_issues=all_issues,
                status_note_concise=note_out["concise"],
                status_note_detailed=note_out["detailed"],
            )

            report = GeneratedReport(
                job_id=job.id,
                file_id=file_record.id,
                status_note_concise=note_out["concise"],
                status_note_detailed=note_out["detailed"],
                recommended_actions_json=json.dumps(note_out["recommended_actions"]),
                status="Pending Approval",
                processed_excel_path=report_paths["processed_excel_path"],
                exception_excel_path=report_paths["exception_excel_path"],
                summary_pdf_path=report_paths["summary_pdf_path"],
                detailed_pdf_path=report_paths["detailed_pdf_path"],
            )
            db.add(report)

            job.status = "Pending Approval"
            job.current_stage = "Completed - Pending Human Approval"
            job.stage_results_json = json.dumps(stage_results)
            job.completed_at = datetime.now(timezone.utc)
            db.commit()

            log_audit(
                db,
                user_id=job.user_id,
                action="AGENT_PIPELINE_COMPLETED",
                entity_type="ProcessingJob",
                entity_id=str(job.id),
                details=f"Processed {file_record.original_filename}: {len(all_issues)} exceptions.",
            )
            return job

        except Exception as exc:
            job.status = "Failed"
            job.error_message = str(exc)
            job.stage_results_json = json.dumps(stage_results)
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
            log_audit(
                db,
                user_id=job.user_id,
                action="AGENT_PIPELINE_FAILED",
                entity_type="ProcessingJob",
                entity_id=str(job.id),
                details=str(exc),
            )
            return job
