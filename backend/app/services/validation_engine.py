import json
import re
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from app.models.models import ValidationRule
from app.services.spreadsheet_service import detect_column_type, serialize_value


def _safe_str(val: Any, max_len: int = 120) -> Optional[str]:
    s = serialize_value(val)
    if s is None:
        return None
    text = str(s)
    return text[:max_len] + "..." if len(text) > max_len else text


def run_data_validation(
    df: pd.DataFrame,
    rules: List[ValidationRule],
    column_type_overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    overrides = column_type_overrides or {}
    issues: List[Dict[str, Any]] = []

    if df.empty:
        issues.append(
            {
                "row_number": None,
                "column_name": None,
                "actual_value": None,
                "exception_type": "Empty Dataset",
                "category": "Structural",
                "severity": "Critical",
                "explanation": "The uploaded spreadsheet contains no data rows.",
                "recommended_action": "Verify the uploaded file or select a different worksheet.",
            }
        )
        return {
            "issues": issues,
            "column_types": {},
            "missing_values_count": 0,
            "duplicate_rows_count": 0,
        }

    # 1. Detect column types
    column_types: Dict[str, str] = {}
    for col in df.columns:
        col_name = str(col)
        column_types[col_name] = overrides.get(col_name, detect_column_type(df[col]))

    # 2. Empty columns
    for col in df.columns:
        col_name = str(col)
        if df[col].isna().all():
            issues.append(
                {
                    "row_number": None,
                    "column_name": col_name,
                    "actual_value": None,
                    "exception_type": "Empty Column",
                    "category": "Structural",
                    "severity": "Low",
                    "explanation": f"Column '{col_name}' is completely empty across all {len(df)} rows.",
                    "recommended_action": "Remove the unused column or populate missing data.",
                }
            )

    # 3. Empty rows
    empty_row_mask = df.isna().all(axis=1)
    for idx in df.index[empty_row_mask]:
        issues.append(
            {
                "row_number": int(idx) + 2,  # +2 accounts for 1-based index + header row
                "column_name": None,
                "actual_value": None,
                "exception_type": "Empty Row",
                "category": "Structural",
                "severity": "Medium",
                "explanation": f"Row {int(idx) + 2} is completely blank.",
                "recommended_action": "Remove blank rows before final reporting.",
            }
        )

    # 4. Duplicate rows
    dup_mask = df.duplicated(keep="first")
    duplicate_rows_count = int(dup_mask.sum())
    for idx in df.index[dup_mask]:
        issues.append(
            {
                "row_number": int(idx) + 2,
                "column_name": None,
                "actual_value": None,
                "exception_type": "Duplicate Record",
                "category": "Duplication",
                "severity": "High",
                "explanation": f"Row {int(idx) + 2} is an exact duplicate of an earlier record.",
                "recommended_action": "Review and deduplicate the repeated record.",
            }
        )

    # 5. Missing values, invalid numeric/date values, inconsistent types
    missing_values_count = 0
    for col in df.columns:
        col_name = str(col)
        expected_type = column_types[col_name]
        if expected_type == "empty":
            continue

        # Missing values
        na_mask = df[col].isna() & (~empty_row_mask)
        missing_values_count += int(na_mask.sum())
        for idx in df.index[na_mask]:
            issues.append(
                {
                    "row_number": int(idx) + 2,
                    "column_name": col_name,
                    "actual_value": None,
                    "exception_type": "Missing Value",
                    "category": "Completeness",
                    "severity": "Medium",
                    "explanation": f"Missing value in column '{col_name}' at row {int(idx) + 2}.",
                    "recommended_action": f"Provide a valid value for '{col_name}'.",
                }
            )

        # Type-specific checks on non-null values
        non_null_series = df[col].dropna()
        if expected_type == "numeric" and not pd.api.types.is_numeric_dtype(df[col]):
            parsed = pd.to_numeric(non_null_series.astype(str).str.strip(), errors="coerce")
            invalid_idx = parsed[parsed.isna()].index
            for idx in invalid_idx:
                issues.append(
                    {
                        "row_number": int(idx) + 2,
                        "column_name": col_name,
                        "actual_value": _safe_str(df.at[idx, col]),
                        "exception_type": "Invalid Numeric Value",
                        "category": "Data Type",
                        "severity": "High",
                        "explanation": f"Expected numeric value in '{col_name}', found '{_safe_str(df.at[idx, col])}'.",
                        "recommended_action": f"Correct the non-numeric entry in '{col_name}'.",
                    }
                )

        if expected_type == "date" and not pd.api.types.is_datetime64_any_dtype(df[col]):
            parsed = pd.to_datetime(
                non_null_series.astype(str).str.strip(), errors="coerce", format="mixed"
            )
            invalid_idx = parsed[parsed.isna()].index
            for idx in invalid_idx:
                issues.append(
                    {
                        "row_number": int(idx) + 2,
                        "column_name": col_name,
                        "actual_value": _safe_str(df.at[idx, col]),
                        "exception_type": "Invalid Date Format",
                        "category": "Format",
                        "severity": "High",
                        "explanation": f"Invalid date format in '{col_name}': '{_safe_str(df.at[idx, col])}'.",
                        "recommended_action": "Standardize the date to YYYY-MM-DD format.",
                    }
                )

    # 6. Configurable Business Rules
    for rule in rules:
        if not rule.is_active:
            continue
        if rule.column_name not in df.columns:
            continue

        col = rule.column_name
        params = {}
        try:
            params = json.loads(rule.parameters_json or "{}")
        except json.JSONDecodeError:
            params = {}

        if rule.rule_type == "required":
            na_idx = df.index[df[col].isna()]
            for idx in na_idx:
                issues.append(
                    {
                        "row_number": int(idx) + 2,
                        "column_name": col,
                        "actual_value": None,
                        "exception_type": f"Rule Violation: {rule.name}",
                        "category": "Business Rule",
                        "severity": rule.severity,
                        "explanation": f"Required column '{col}' is empty (Rule: {rule.name}).",
                        "recommended_action": f"Populate required field '{col}'.",
                    }
                )

        elif rule.rule_type == "unique":
            non_null = df[col].dropna()
            dup_id_mask = non_null.duplicated(keep="first")
            for idx in non_null.index[dup_id_mask]:
                issues.append(
                    {
                        "row_number": int(idx) + 2,
                        "column_name": col,
                        "actual_value": _safe_str(df.at[idx, col]),
                        "exception_type": "Duplicate Identifier",
                        "category": "Duplication",
                        "severity": rule.severity,
                        "explanation": f"Duplicate identifier '{_safe_str(df.at[idx, col])}' in '{col}' (Rule: {rule.name}).",
                        "recommended_action": f"Ensure '{col}' values are unique.",
                    }
                )

        elif rule.rule_type == "min_max":
            min_val = params.get("min")
            max_val = params.get("max")
            numeric_col = pd.to_numeric(df[col], errors="coerce")
            for idx in df.index[numeric_col.notna()]:
                val = float(numeric_col.at[idx])
                if (min_val is not None and val < float(min_val)) or (
                    max_val is not None and val > float(max_val)
                ):
                    issues.append(
                        {
                            "row_number": int(idx) + 2,
                            "column_name": col,
                            "actual_value": _safe_str(val),
                            "exception_type": "Out-of-Range Value",
                            "category": "Threshold Violation",
                            "severity": rule.severity,
                            "explanation": f"Value {val} in '{col}' violates allowed range [{min_val}, {max_val}] (Rule: {rule.name}).",
                            "recommended_action": f"Verify and correct '{col}' to fall within [{min_val}, {max_val}].",
                        }
                    )

        elif rule.rule_type == "allowed_values":
            allowed = set(str(v).strip() for v in params.get("values", []))
            if allowed:
                non_null = df[col].dropna()
                for idx in non_null.index:
                    val_str = str(non_null.at[idx]).strip()
                    if val_str not in allowed:
                        issues.append(
                            {
                                "row_number": int(idx) + 2,
                                "column_name": col,
                                "actual_value": _safe_str(val_str),
                                "exception_type": "Unexpected Text Value",
                                "category": "Business Rule",
                                "severity": rule.severity,
                                "explanation": f"Unexpected value '{val_str}' in '{col}'. Allowed: {', '.join(sorted(allowed))}.",
                                "recommended_action": f"Update '{col}' to one of the allowed values.",
                            }
                        )

        elif rule.rule_type == "regex":
            pattern = params.get("pattern")
            if pattern:
                compiled = re.compile(pattern)
                non_null = df[col].dropna()
                for idx in non_null.index:
                    val_str = str(non_null.at[idx]).strip()
                    if not compiled.match(val_str):
                        issues.append(
                            {
                                "row_number": int(idx) + 2,
                                "column_name": col,
                                "actual_value": _safe_str(val_str),
                                "exception_type": f"Pattern Mismatch: {rule.name}",
                                "category": "Format",
                                "severity": rule.severity,
                                "explanation": f"Value '{val_str}' in '{col}' does not match expected pattern '{pattern}'.",
                                "recommended_action": f"Format '{col}' to match '{pattern}'.",
                            }
                        )

    return {
        "issues": issues,
        "column_types": column_types,
        "missing_values_count": missing_values_count,
        "duplicate_rows_count": duplicate_rows_count,
    }
