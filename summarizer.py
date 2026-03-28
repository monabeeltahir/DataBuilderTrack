from pathlib import Path
from typing import Dict, Optional, Tuple

import pandas as pd

from data_loader import load_parameter_file


def get_condition_paths(all_paths: dict, condition: str) -> Tuple[Path, Path]:
    if condition == "Stained":
        return all_paths["stained_quad"], all_paths["stained_linear"]
    elif condition == "Unstained":
        return all_paths["unstained_quad"], all_paths["unstained_linear"]
    else:
        raise ValueError(f"Unsupported condition: {condition}")


def get_condition_filenames(condition: str, cfg):
    """
    Return the correct filenames depending on whether the folder
    is Stained or Unstained.
    """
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


def outer_merge_on_id(frames: Dict[str, Optional[pd.DataFrame]]) -> Optional[pd.DataFrame]:
    """
    Outer merge all available parameter dataframes on id.
    """
    available = [df for df in frames.values() if df is not None]
    if not available:
        return None

    merged = available[0].copy()
    for df in available[1:]:
        merged = pd.merge(merged, df, on="id", how="outer")

    return merged


def summarize_run(
    experiment_label: str,
    experiment_root: str,
    sample_name: str,
    condition: str,
    run_name: str,
    quad_dir: Path,
    linear_dir: Path,
    cfg,
) -> Optional[dict]:
    """
    Build one row of experiment-level summary statistics.
    """
    filenames = get_condition_filenames(condition, cfg)

    df_a2 = load_parameter_file(quad_dir, filenames["a2"], "a2_quad")
    df_b1 = load_parameter_file(quad_dir, filenames["b1"], "b1_quad")
    df_c0 = load_parameter_file(quad_dir, filenames["c0"], "c0_quad")
    df_slope = load_parameter_file(linear_dir, filenames["slope"], "slope_inverted")
    df_intercept = load_parameter_file(linear_dir, filenames["intercept"], "intercept")

    merged = outer_merge_on_id({
        "a2": df_a2,
        "b1": df_b1,
        "c0": df_c0,
        "slope": df_slope,
        "intercept": df_intercept,
    })

    if merged is None or merged.empty:
        print(f"[WARN] No usable parameter data for {experiment_label} | {sample_name} | {condition}")
        return None

    row = {
        "experiment_label": experiment_label,
        "experiment_path": experiment_root,
        "sample_name": sample_name,
        "condition": condition,
        "run_name": run_name,
        "quad_dir": str(quad_dir),
        "linear_dir": str(linear_dir),

        "a2_file_used": filenames["a2"],
        "b1_file_used": filenames["b1"],
        "c0_file_used": filenames["c0"],
        "slope_file_used": filenames["slope"],
        "intercept_file_used": filenames["intercept"],

        "n_a2_rows": 0 if df_a2 is None else len(df_a2),
        "n_b1_rows": 0 if df_b1 is None else len(df_b1),
        "n_c0_rows": 0 if df_c0 is None else len(df_c0),
        "n_slope_rows": 0 if df_slope is None else len(df_slope),
        "n_intercept_rows": 0 if df_intercept is None else len(df_intercept),
        "n_merged_ids": len(merged),

        "mean_a2_quad": merged["a2_quad"].mean() if "a2_quad" in merged.columns else pd.NA,
        "mean_b1_quad": merged["b1_quad"].mean() if "b1_quad" in merged.columns else pd.NA,
        "mean_c0_quad": merged["c0_quad"].mean() if "c0_quad" in merged.columns else pd.NA,
        "mean_slope_inverted": merged["slope_inverted"].mean() if "slope_inverted" in merged.columns else pd.NA,
        "mean_intercept": merged["intercept"].mean() if "intercept" in merged.columns else pd.NA,

        "std_a2_quad": merged["a2_quad"].std() if "a2_quad" in merged.columns else pd.NA,
        "std_b1_quad": merged["b1_quad"].std() if "b1_quad" in merged.columns else pd.NA,
        "std_c0_quad": merged["c0_quad"].std() if "c0_quad" in merged.columns else pd.NA,
        "std_slope_inverted": merged["slope_inverted"].std() if "slope_inverted" in merged.columns else pd.NA,
        "std_intercept": merged["intercept"].std() if "intercept" in merged.columns else pd.NA,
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