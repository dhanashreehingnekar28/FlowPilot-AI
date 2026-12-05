from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import settings


def _auto_fit_columns(ws) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value or "")
            if len(val) > max_len:
                max_len = len(val)
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 45)


def _style_header(ws) -> None:
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font


def generate_reports(
    job_id: int,
    filename: str,
    domain: str,
    df: pd.DataFrame,
    issues: List[Dict[str, Any]],
    status_note_concise: str,
    status_note_detailed: str,
    report_status: str = "Pending Approval",
) -> Dict[str, str]:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    base_name = f"job_{job_id}_{timestamp}"

    processed_excel_path = settings.REPORT_DIR / f"{base_name}_processed.xlsx"
    exception_excel_path = settings.REPORT_DIR / f"{base_name}_exceptions.xlsx"
    summary_pdf_path = settings.REPORT_DIR / f"{base_name}_summary.pdf"
    detailed_pdf_path = settings.REPORT_DIR / f"{base_name}_detailed.pdf"

    # Build row-level exception mapping
    row_issues_map: Dict[int, List[Dict[str, Any]]] = {}
    for issue in issues:
        rn = issue.get("row_number")
        if rn is not None:
            row_issues_map.setdefault(rn, []).append(issue)

    severity_rank = {"Critical": 5, "High": 4, "Medium": 3, "Low": 2, "Informational": 1}

    annotated_df = df.copy()
    statuses = []
    severities = []
    explanations = []
    for idx in annotated_df.index:
        rn = int(idx) + 2
        r_issues = row_issues_map.get(rn, [])
        if not r_issues:
            statuses.append("Normal")
            severities.append("None")
            explanations.append("")
        else:
            statuses.append("Flagged")
            top_sev = max(r_issues, key=lambda x: severity_rank.get(x["severity"], 0))["severity"]
            severities.append(top_sev)
            explanations.append(" | ".join(i["explanation"] for i in r_issues[:3]))

    annotated_df["Exception_Status"] = statuses
    annotated_df["Exception_Severity"] = severities
    annotated_df["Exception_Explanation"] = explanations

    flagged_df = annotated_df[annotated_df["Exception_Status"] == "Flagged"].copy()

    # Exception Summary DataFrame
    type_counts = Counter(i["exception_type"] for i in issues)
    summary_rows = [{"Exception Type": k, "Count": v} for k, v in type_counts.most_common()]
    if not summary_rows:
        summary_rows = [{"Exception Type": "None", "Count": 0}]
    exc_summary_df = pd.DataFrame(summary_rows)

    # Analysis Summary DataFrame
    analysis_df = pd.DataFrame(
        [
            {"Metric": "Filename", "Value": filename},
            {"Metric": "Domain", "Value": domain},
            {"Metric": "Processing Date (UTC)", "Value": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")},
            {"Metric": "Report Status", "Value": report_status},
            {"Metric": "Total Rows", "Value": len(df)},
            {"Metric": "Flagged Rows", "Value": len(flagged_df)},
            {"Metric": "Total Exceptions", "Value": len(issues)},
            {"Metric": "Status Note", "Value": status_note_concise},
        ]
    )

    # 1. Processed Excel Workbook (4 required sheets)
    with pd.ExcelWriter(processed_excel_path, engine="openpyxl") as writer:
        annotated_df.to_excel(writer, sheet_name="Original Data", index=False)
        exc_summary_df.to_excel(writer, sheet_name="Exception Summary", index=False)
        flagged_df.to_excel(writer, sheet_name="Flagged Records", index=False)
        analysis_df.to_excel(writer, sheet_name="Analysis Summary", index=False)
        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            _style_header(ws)
            _auto_fit_columns(ws)

    # 2. Exception Report Excel
    exc_records_df = pd.DataFrame(issues) if issues else pd.DataFrame(
        columns=["row_number", "column_name", "actual_value", "exception_type", "severity", "explanation", "recommended_action"]
    )
    with pd.ExcelWriter(exception_excel_path, engine="openpyxl") as writer:
        exc_records_df.to_excel(writer, sheet_name="Exceptions", index=False)
        ws = writer.sheets["Exceptions"]
        _style_header(ws)
        _auto_fit_columns(ws)

    # 3. Summary PDF
    _build_pdf(
        path=summary_pdf_path,
        title="FlowPilot AI – Executive Summary Report",
        filename=filename,
        domain=domain,
        report_status=report_status,
        total_rows=len(df),
        flagged_rows=len(flagged_df),
        total_exceptions=len(issues),
        status_note=status_note_concise,
        issues=issues[:15],
    )

    # 4. Detailed PDF
    _build_pdf(
        path=detailed_pdf_path,
        title="FlowPilot AI – Detailed Processing Report",
        filename=filename,
        domain=domain,
        report_status=report_status,
        total_rows=len(df),
        flagged_rows=len(flagged_df),
        total_exceptions=len(issues),
        status_note=status_note_detailed,
        issues=issues[:100],
    )

    return {
        "processed_excel_path": str(processed_excel_path),
        "exception_excel_path": str(exception_excel_path),
        "summary_pdf_path": str(summary_pdf_path),
        "detailed_pdf_path": str(detailed_pdf_path),
    }


def _build_pdf(
    path: Path,
    title: str,
    filename: str,
    domain: str,
    report_status: str,
    total_rows: int,
    flagged_rows: int,
    total_exceptions: int,
    status_note: str,
    issues: List[Dict[str, Any]],
) -> None:
    doc = SimpleDocTemplate(str(path), pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(title, styles["Title"]))
    elements.append(Spacer(1, 12))

    meta_data = [
        ["File Name", filename],
        ["Domain", domain],
        ["Generated At (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")],
        ["Report Status", report_status],
        ["Total Records", str(total_rows)],
        ["Flagged Records", str(flagged_rows)],
        ["Total Exceptions", str(total_exceptions)],
    ]
    meta_table = Table(meta_data, colWidths=[150, 350])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("Status Note", styles["Heading2"]))
    for line in status_note.split("\n"):
        if line.strip():
            elements.append(Paragraph(line, styles["BodyText"]))
    elements.append(Spacer(1, 16))

    if issues:
        elements.append(Paragraph("Flagged Exceptions", styles["Heading2"]))
        table_data = [["Row", "Column", "Type", "Severity", "Explanation"]]
        for i in issues:
            table_data.append(
                [
                    str(i.get("row_number") or "-"),
                    str(i.get("column_name") or "-")[:20],
                    str(i.get("exception_type") or "-")[:25],
                    str(i.get("severity") or "-"),
                    str(i.get("explanation") or "-")[:65],
                ]
            )
        exc_table = Table(table_data, colWidths=[35, 85, 110, 65, 215])
        exc_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(exc_table)

    doc.build(elements)
