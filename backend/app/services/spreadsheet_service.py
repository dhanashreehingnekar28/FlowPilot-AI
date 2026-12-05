from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import openpyxl
import pandas as pd


ALLOWED_EXTENSIONS = {".xlsx", ".csv"}


def detect_column_type(series: pd.Series) -> str:
    non_null = series.dropna()
    if len(non_null) == 0:
        return "empty"

    if pd.api.types.is_bool_dtype(non_null):
        return "boolean"
    if pd.api.types.is_numeric_dtype(non_null):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(non_null):
        return "date"

    as_str = non_null.astype(str).str.strip()
    # Try numeric conversion
    numeric_parsed = pd.to_numeric(as_str, errors="coerce")
    if numeric_parsed.notna().mean() >= 0.8:
        return "numeric"

    # Try date conversion
    try:
        date_parsed = pd.to_datetime(as_str, errors="coerce", format="mixed")
        if date_parsed.notna().mean() >= 0.8:
            return "date"
    except Exception:
        pass

    return "text"


def get_excel_sheet_names(file_path: Path) -> List[str]:
    wb = openpyxl.load_workbook(filename=file_path, read_only=True, data_only=True)
    try:
        return list(wb.sheetnames)
    finally:
        wb.close()


def read_spreadsheet(
    file_path: Path, file_type: str, sheet_name: Optional[str] = None
) -> Tuple[pd.DataFrame, List[str], Optional[str]]:
    if file_type == "csv":
        try:
            df = pd.read_csv(file_path)
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding="latin-1")
        return df, [], None

    if file_type == "xlsx":
        sheet_names = get_excel_sheet_names(file_path)
        if not sheet_names:
            raise ValueError("Excel workbook contains no worksheets.")
        target_sheet = sheet_name if sheet_name and sheet_name in sheet_names else sheet_names[0]
        df = pd.read_excel(file_path, sheet_name=target_sheet, engine="openpyxl")
        return df, sheet_names, target_sheet

    raise ValueError(f"Unsupported file type: {file_type}")


def serialize_value(val: Any) -> Any:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    if pd.isna(val):
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (pd.Timestamp,)):
        return val.isoformat()
    return str(val) if not isinstance(val, (int, float, bool, str)) else val


def build_file_metadata_and_preview(
    df: pd.DataFrame, column_type_overrides: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    overrides = column_type_overrides or {}
    columns_info: List[Dict[str, Any]] = []
    missing_counts: Dict[str, int] = {}

    for col in df.columns:
        col_name = str(col)
        missing_count = int(df[col].isna().sum())
        missing_counts[col_name] = missing_count
        detected_type = overrides.get(col_name, detect_column_type(df[col]))
        columns_info.append(
            {
                "name": col_name,
                "detected_type": detected_type,
                "missing_count": missing_count,
                "non_null_count": int(df[col].notna().sum()),
            }
        )

    duplicate_row_count = int(df.duplicated().sum())
    preview_df = df.head(20)
    preview_rows = [
        {str(k): serialize_value(v) for k, v in row.items()}
        for row in preview_df.to_dict(orient="records")
    ]

    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": columns_info,
        "missing_value_counts": missing_counts,
        "duplicate_row_count": duplicate_row_count,
        "preview_rows": preview_rows,
    }
