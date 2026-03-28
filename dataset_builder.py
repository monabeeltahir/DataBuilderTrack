from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from data_loader import load_gate_ids, load_parameter_file


def get_condition_paths(all_paths: dict, condition: str) -> Tuple[Path, Path]:
    if condition == "Stained":
        return all_paths["stained_quad"], all_paths["stained_linear"]
    elif condition == "Unstained":
        return all_paths["unstained_quad"], all_paths["unstained_linear"]
    else:
        raise ValueError(f"Unsupported condition: {condition}")


def get_condition_filenames(condition: str, cfg) -> Dict[str, str]:
    if condition == "Stained":
        return {
            "a2": cfg.stained_a2_filename,
            "b1": cfg.stained_b1_filename,
            "c0": cfg.stained_c0_filename,
            "slope": cfg.stained_slope_filename,
            "intercept": cfg.stained_intercept_filename,
        }
    elif condition == "Unstained":
        return {
            "a2": cfg.unstained_a2_filename,
            "b1": cfg.unstained_b1_filename,
            "c0": cfg.unstained_c0_filename,
            "slope": cfg.unstained_slope_filename,
            "intercept": cfg.unstained_intercept_filename,
        }
    else:
        raise ValueError(f"Unsupported condition: {condition}")


def outer_merge_on_id(frames: List[Optional[pd.DataFrame]]) -> Optional[pd.DataFrame]:
    available = [df for df in frames if df is not None]
    if not available:
        return None

    merged = available[0].copy()
    for df in available[1:]:
        merged = pd.merge(merged, df, on="id", how="outer")

    return merged


def build_cell_level_run_dataset(
    experiment_label: str,
    experiment_root: str,
    sample_name: str,
    condition: str,
    run_name: str,
    quad_dir: Path,
    linear_dir: Path,
    cfg,
) -> Optional[pd.DataFrame]:
    """
    Build one cell-level dataset for one run.
    Each row = one cell id

    IMPORTANT:
    - Keep missing parameter values
    - Keep missing flag values too for now
    """
    filenames = get_condition_filenames(condition, cfg)

    # Continuous parameter values
    df_a2 = load_parameter_file(quad_dir, filenames["a2"], cfg.a2_value_column)
    df_b1 = load_parameter_file(quad_dir, filenames["b1"], cfg.b1_value_column)
    df_c0 = load_parameter_file(quad_dir, filenames["c0"], cfg.c0_value_column)
    df_slope = load_parameter_file(linear_dir, filenames["slope"], cfg.slope_value_column)
    df_intercept = load_parameter_file(linear_dir, filenames["intercept"], cfg.intercept_value_column)

    # Binary gate-membership / flag indicators from actual file flag column
    gate_slope = load_gate_ids(linear_dir, filenames["slope"], "deflected_linear_slope")
    gate_intercept = load_gate_ids(linear_dir, filenames["intercept"], "deflected_linear_intercept")
    gate_a2 = load_gate_ids(quad_dir, filenames["a2"], "deflected_a2_quad")
    gate_b1 = load_gate_ids(quad_dir, filenames["b1"], "deflected_b1_quad")
    gate_c0 = load_gate_ids(quad_dir, filenames["c0"], "deflected_c0_quad")

    merged = outer_merge_on_id([
        df_a2,
        df_b1,
        df_c0,
        df_slope,
        df_intercept,
        gate_slope,
        gate_intercept,
        gate_a2,
        gate_b1,
        gate_c0,
    ])

    if merged is None or merged.empty:
        print(f"[WARN] No usable cell-level data for {experiment_label} | {sample_name} | {condition}")
        return None

    binary_cols = [
        "deflected_linear_slope",
        "deflected_linear_intercept",
        "deflected_a2_quad",
        "deflected_b1_quad",
        "deflected_c0_quad",
    ]

    # Keep missing flags as missing for now
    for col in binary_cols:
        if col not in merged.columns:
            merged[col] = pd.Series([pd.NA] * len(merged), dtype="Int64")
        else:
            merged[col] = merged[col].astype("Int64")

    # Optional vote columns:
    # only compute from available flags; rows with all missing remain missing
    vote_frame = merged[binary_cols].copy()

    merged["n_available_deflection_flags"] = vote_frame.notna().sum(axis=1)

    merged["n_deflection_votes"] = vote_frame.fillna(0).sum(axis=1).astype("Int64")
    merged.loc[merged["n_available_deflection_flags"] == 0, "n_deflection_votes"] = pd.NA

    merged["deflected_any"] = pd.Series(
        (vote_frame.fillna(0).sum(axis=1) > 0).astype("Int64"),
        dtype="Int64"
    )
    merged.loc[merged["n_available_deflection_flags"] == 0, "deflected_any"] = pd.NA

    merged["deflected_all"] = pd.Series(
        (vote_frame.eq(1).all(axis=1) & vote_frame.notna().all(axis=1)).astype("Int64"),
        dtype="Int64"
    )
    merged.loc[merged["n_available_deflection_flags"] == 0, "deflected_all"] = pd.NA

    # Metadata
    merged.insert(0, "experiment_label", experiment_label)
    merged.insert(1, "experiment_path", experiment_root)
    merged.insert(2, "sample_name", sample_name)
    merged.insert(3, "condition", condition)
    merged.insert(4, "run_name", run_name)
    merged.insert(5, "quad_dir", str(quad_dir))
    merged.insert(6, "linear_dir", str(linear_dir))

    return merged


def summarize_cell_level_dataset(df_cells: pd.DataFrame) -> Dict:
    """
    Create one experiment-level summary row from a cell-level dataframe.
    """
    row = {
        "experiment_label": df_cells["experiment_label"].iloc[0],
        "experiment_path": df_cells["experiment_path"].iloc[0],
        "sample_name": df_cells["sample_name"].iloc[0],
        "condition": df_cells["condition"].iloc[0],
        "run_name": df_cells["run_name"].iloc[0],
        "quad_dir": df_cells["quad_dir"].iloc[0],
        "linear_dir": df_cells["linear_dir"].iloc[0],

        "n_cells_total": len(df_cells),

        "mean_a2_quad": df_cells["a2_quad"].mean() if "a2_quad" in df_cells.columns else pd.NA,
        "mean_b1_quad": df_cells["b1_quad"].mean() if "b1_quad" in df_cells.columns else pd.NA,
        "mean_c0_quad": df_cells["c0_quad"].mean() if "c0_quad" in df_cells.columns else pd.NA,
        "mean_slope_inverted": df_cells["slope_inverted"].mean() if "slope_inverted" in df_cells.columns else pd.NA,
        "mean_intercept": df_cells["intercept"].mean() if "intercept" in df_cells.columns else pd.NA,

        "std_a2_quad": df_cells["a2_quad"].std() if "a2_quad" in df_cells.columns else pd.NA,
        "std_b1_quad": df_cells["b1_quad"].std() if "b1_quad" in df_cells.columns else pd.NA,
        "std_c0_quad": df_cells["c0_quad"].std() if "c0_quad" in df_cells.columns else pd.NA,
        "std_slope_inverted": df_cells["slope_inverted"].std() if "slope_inverted" in df_cells.columns else pd.NA,
        "std_intercept": df_cells["intercept"].std() if "intercept" in df_cells.columns else pd.NA,

        "n_deflected_linear_slope": int(df_cells["deflected_linear_slope"].sum()),
        "n_deflected_linear_intercept": int(df_cells["deflected_linear_intercept"].sum()),
        "n_deflected_a2_quad": int(df_cells["deflected_a2_quad"].sum()),
        "n_deflected_b1_quad": int(df_cells["deflected_b1_quad"].sum()),
        "n_deflected_c0_quad": int(df_cells["deflected_c0_quad"].sum()),

        "n_deflected_any": int(df_cells["deflected_any"].sum()),
        "n_deflected_all": int(df_cells["deflected_all"].sum()),

        "frac_deflected_linear_slope": df_cells["deflected_linear_slope"].mean(),
        "frac_deflected_linear_intercept": df_cells["deflected_linear_intercept"].mean(),
        "frac_deflected_a2_quad": df_cells["deflected_a2_quad"].mean(),
        "frac_deflected_b1_quad": df_cells["deflected_b1_quad"].mean(),
        "frac_deflected_c0_quad": df_cells["deflected_c0_quad"].mean(),

        "frac_deflected_any": df_cells["deflected_any"].mean(),
        "frac_deflected_all": df_cells["deflected_all"].mean(),
        "mean_n_deflection_votes": df_cells["n_deflection_votes"].mean(),
    }

    return row


def save_dataset(df: pd.DataFrame, output_excel_file: str, output_csv_file: str) -> None:
    out_xlsx = Path(output_excel_file)
    out_csv = Path(output_csv_file)

    out_xlsx.parent.mkdir(parents=True, exist_ok=True)
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    df.to_excel(out_xlsx, index=False)
    df.to_csv(out_csv, index=False)

    print(f"[DONE] Saved Excel dataset: {out_xlsx}")
    print(f"[DONE] Saved CSV dataset  : {out_csv}")