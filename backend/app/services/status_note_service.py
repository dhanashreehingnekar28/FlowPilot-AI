from collections import Counter
from typing import Any, Dict, List


def generate_status_note(
    filename: str,
    domain: str,
    total_rows: int,
    normal_records: int,
    flagged_records: int,
    issues: List[Dict[str, Any]],
    ml_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Deterministic, template-based status note generator grounded strictly in actual findings.
    Works completely offline without external LLM API keys.
    """
    rule_issues = [i for i in issues if not i.get("is_ml_anomaly")]
    ml_anomalies = [i for i in issues if i.get("is_ml_anomaly")]

    type_counts = Counter(i["exception_type"] for i in rule_issues)
    severity_counts = Counter(i["severity"] for i in rule_issues)

    if not rule_issues and not ml_anomalies:
        concise = (
            f"Spreadsheet analysis completed successfully for '{filename}' ({domain} domain). "
            f"All {total_rows} records passed validation with zero exceptions detected."
        )
        detailed = (
            f"Dataset Overview:\n"
            f"- File: {filename}\n"
            f"- Domain: {domain}\n"
            f"- Total Records Examined: {total_rows}\n"
            f"- Normal Records: {normal_records}\n"
            f"- Flagged Records: 0\n\n"
            f"Validation Summary:\n"
            f"No missing values, duplicate records, format errors, or business rule violations were detected. "
            f"The dataset is ready for human review and final approval."
        )
        actions = ["Review summary and approve the report for finalization."]
        return {
            "concise": concise,
            "detailed": detailed,
            "recommended_actions": actions,
        }

    top_types = ", ".join(f"{count} {etype.lower()}" for etype, count in type_counts.most_common(4))
    critical_count = severity_counts.get("Critical", 0)
    high_count = severity_counts.get("High", 0)

    concise_parts = [
        f"Spreadsheet analysis completed for '{filename}'.",
        f"A total of {total_rows} records were examined: {normal_records} normal and {flagged_records} flagged.",
    ]
    if rule_issues:
        concise_parts.append(
            f"{len(rule_issues)} rule-based exceptions were detected ({top_types})."
        )
    if ml_anomalies:
        concise_parts.append(
            f"Additionally, {len(ml_anomalies)} statistical anomalies were flagged by Isolation Forest for review."
        )
    concise_parts.append("Please review the flagged records before approving the final report.")
    concise = " ".join(concise_parts)

    lines = [
        "Dataset Overview:",
        f"- File: {filename}",
        f"- Domain: {domain}",
        f"- Total Records Examined: {total_rows}",
        f"- Normal Records: {normal_records}",
        f"- Flagged Records: {flagged_records}",
        "",
        "Severity Breakdown (Rule-Based Validation):",
        f"- Critical: {critical_count}",
        f"- High: {high_count}",
        f"- Medium: {severity_counts.get('Medium', 0)}",
        f"- Low: {severity_counts.get('Low', 0)}",
        "",
        "Top Exception Categories:",
    ]
    for etype, count in type_counts.most_common(5):
        lines.append(f"- {etype}: {count}")

    if ml_result.get("executed"):
        lines.extend(
            [
                "",
                "Machine Learning Anomaly Detection:",
                f"- Features analyzed: {', '.join(ml_result.get('features_used', []))}",
                f"- Statistical outliers flagged: {len(ml_anomalies)} (advisory only; not confirmed errors)",
            ]
        )
    elif ml_result.get("skipped_reason"):
        lines.extend(
            [
                "",
                "Machine Learning Anomaly Detection:",
                f"- Skipped: {ml_result['skipped_reason']}",
            ]
        )

    actions: List[str] = []
    if critical_count > 0 or high_count > 0:
        actions.append(
            f"Prioritize resolving {critical_count + high_count} Critical/High severity exceptions in the Exception Center."
        )
    if type_counts.get("Missing Value", 0) > 0:
        actions.append("Populate missing required values in the source spreadsheet.")
    if type_counts.get("Duplicate Record", 0) > 0 or type_counts.get("Duplicate Identifier", 0) > 0:
        actions.append("Deduplicate repeated rows or identifier records.")
    if ml_anomalies:
        actions.append("Inspect ML-flagged statistical anomalies to confirm whether they represent valid edge cases.")
    actions.append("Verify all findings and submit approval or rejection in the Approval Center.")

    return {
        "concise": concise,
        "detailed": "\n".join(lines),
        "recommended_actions": actions,
    }
