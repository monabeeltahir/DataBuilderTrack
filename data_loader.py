from pathlib import Path
from typing import Optional

import pandas as pd


def read_csv_if_exists(csv_path: Path) -> Optional[pd.DataFrame]:
    if not csv_path.exists():
        print(f"[WARN] File not found: {csv_path}")
        return None

    try:
        return pd.read_csv(csv_path)
    except Exception as exc:
        print(f"[ERROR] Failed to read CSV: {csv_path}\nReason: {exc}")
        return None


def load_experiment_table(excel_file: str, experiment_path_column: str) -> pd.DataFrame:
    df = pd.read_excel(excel_file)

    if experiment_path_column not in df.columns:
        raise ValueError(
            f"Column '{experiment_path_column}' not found in Excel file. "
            f"Available columns: {list(df.columns)}"
        )

    return df[df[experiment_path_column].notna()].copy()


def load_parameter_file(
    folder_path: Path,
    filename: str,
    value_column: str,
) -> Optional[pd.DataFrame]:
    """
    Load a parameter CSV and return:
      ['id', value_column]

    IMPORTANT:
    - Keep rows even if value_column is missing (NaN)
    - Do NOT drop missing values
    """
    csv_path = folder_path / filename
    df = read_csv_if_exists(csv_path)

    if df is None:
        return None

    required = {"id", value_column}
    if not required.issubset(df.columns):
        print(f"[WARN] Missing required columns in {csv_path}. Needed: {required}")
        return None

    out = df[["id", value_column]].copy()
    out[value_column] = pd.to_numeric(out[value_column], errors="coerce")

    # Keep NaNs intentionally
    out = out.drop_duplicates(subset=["id"]).copy()

    return out


def _coerce_bool_like_to_int_or_na(series: pd.Series) -> pd.Series:
    """
    Convert boolean-like values to:
      True  -> 1
      False -> 0
      other/missing -> <NA>
    """
    def convert(v):
        if pd.isna(v):
            return pd.NA
        if isinstance(v, bool):
            return 1 if v else 0

        s = str(v).strip().lower()
        if s in {"true", "1", "yes"}:
            return 1
        if s in {"false", "0", "no"}:
            return 0
        return pd.NA

    return series.apply(convert).astype("Int64")


def load_gate_ids(
    folder_path: Path,
    filename: str,
    deflection_column_name: str,
    flag_column_in_file: str = "is_deflected",
) -> Optional[pd.DataFrame]:
    """
    Load gate file using explicit flag column from the file.

    Returns:
      ['id', deflection_column_name]

    IMPORTANT:
    - Uses the file's is_deflected column
    - Keeps missing flags as <NA>
    - Does NOT assume every row is deflected
    """
    csv_path = folder_path / filename
    df = read_csv_if_exists(csv_path)

    if df is None:
        return None

    if "id" not in df.columns:
        print(f"[WARN] Missing 'id' column in {csv_path}")
        return None

    if flag_column_in_file not in df.columns:
        print(f"[WARN] Missing '{flag_column_in_file}' column in {csv_path}")
        return None

    out = df[["id", flag_column_in_file]].copy()
    out[deflection_column_name] = _coerce_bool_like_to_int_or_na(out[flag_column_in_file])
    out = out[["id", deflection_column_name]].drop_duplicates(subset=["id"]).copy()

    return out