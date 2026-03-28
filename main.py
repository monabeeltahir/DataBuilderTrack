from pathlib import Path

import pandas as pd

from config import AppConfig
from data_loader import load_experiment_table
from path_utils import build_sample_paths, get_existing_samples
from dataset_builder import (
    build_cell_level_run_dataset,
    get_condition_paths,
    save_dataset,
    summarize_cell_level_dataset,
)


def get_experiment_label(experiment_root: str) -> str:
    return Path(experiment_root).name


def main() -> None:
    cfg = AppConfig()

    experiment_df = load_experiment_table(
        excel_file=cfg.excel_file,
        experiment_path_column=cfg.experiment_path_column,
    )

    all_cell_dfs = []
    experiment_summary_rows = []

    for _, row in experiment_df.iterrows():
        experiment_root = str(row[cfg.experiment_path_column]).strip()
        experiment_label = get_experiment_label(experiment_root)

        existing_samples = get_existing_samples(
            experiment_root=experiment_root,
            candidate_samples=cfg.sample_names,
        )

        if not existing_samples:
            print("=" * 100)
            print(f"[WARN] No sample folders found in experiment: {experiment_root}")
            continue

        print("=" * 100)
        print(f"[INFO] Found samples for {experiment_label}: {existing_samples}")

        for sample_name in existing_samples:
            if sample_name not in cfg.sample_run_map:
                print(f"[WARN] No run mapping found for {sample_name}. Skipping.")
                continue

            run_name = cfg.sample_run_map[sample_name]
            all_paths = build_sample_paths(experiment_root, sample_name, run_name)

            for condition in cfg.conditions:
                quad_dir, linear_dir = get_condition_paths(all_paths, condition)

                print("-" * 100)
                print(f"[INFO] Processing {experiment_label} | {sample_name} | {condition} | {run_name}")

                if not quad_dir.exists():
                    print(f"[WARN] Quad directory missing: {quad_dir}")
                    continue

                if not linear_dir.exists():
                    print(f"[WARN] Linear directory missing: {linear_dir}")
                    continue

                df_cells = build_cell_level_run_dataset(
                    experiment_label=experiment_label,
                    experiment_root=experiment_root,
                    sample_name=sample_name,
                    condition=condition,
                    run_name=run_name,
                    quad_dir=quad_dir,
                    linear_dir=linear_dir,
                    cfg=cfg,
                )

                if df_cells is None or df_cells.empty:
                    continue

                all_cell_dfs.append(df_cells)
                experiment_summary_rows.append(summarize_cell_level_dataset(df_cells))

    if not all_cell_dfs:
        print("[WARN] No cell-level data was generated.")
        return

    # -----------------------------
    # Combined cell-level dataset
    # -----------------------------
    df_cell_master = pd.concat(all_cell_dfs, ignore_index=True)

    desired_cell_order = [
        "experiment_label",
        "experiment_path",
        "sample_name",
        "condition",
        "run_name",
        "quad_dir",
        "linear_dir",
        "id",
        "slope_inverted",
        "intercept",
        "a2_quad",
        "b1_quad",
        "c0_quad",
        "deflected_linear_slope",
        "deflected_linear_intercept",
        "deflected_a2_quad",
        "deflected_b1_quad",
        "deflected_c0_quad",
        "n_deflection_votes",
        "deflected_any",
        "deflected_all",
    ]
    existing_cell_cols = [c for c in desired_cell_order if c in df_cell_master.columns]
    df_cell_master = df_cell_master[existing_cell_cols]

    save_dataset(
        df=df_cell_master,
        output_excel_file=cfg.output_cell_excel_file,
        output_csv_file=cfg.output_cell_csv_file,
    )

    # -----------------------------
    # Combined experiment-level dataset
    # -----------------------------
    df_experiment_summary = pd.DataFrame(experiment_summary_rows)

    desired_exp_order = [
        "experiment_label",
        "experiment_path",
        "sample_name",
        "condition",
        "run_name",
        "quad_dir",
        "linear_dir",
        "n_cells_total",
        "mean_a2_quad",
        "mean_b1_quad",
        "mean_c0_quad",
        "mean_slope_inverted",
        "mean_intercept",
        "std_a2_quad",
        "std_b1_quad",
        "std_c0_quad",
        "std_slope_inverted",
        "std_intercept",
        "n_deflected_linear_slope",
        "n_deflected_linear_intercept",
        "n_deflected_a2_quad",
        "n_deflected_b1_quad",
        "n_deflected_c0_quad",
        "n_deflected_any",
        "n_deflected_all",
        "frac_deflected_linear_slope",
        "frac_deflected_linear_intercept",
        "frac_deflected_a2_quad",
        "frac_deflected_b1_quad",
        "frac_deflected_c0_quad",
        "frac_deflected_any",
        "frac_deflected_all",
        "mean_n_deflection_votes",
    ]
    existing_exp_cols = [c for c in desired_exp_order if c in df_experiment_summary.columns]
    df_experiment_summary = df_experiment_summary[existing_exp_cols]

    save_dataset(
        df=df_experiment_summary,
        output_excel_file=cfg.output_experiment_excel_file,
        output_csv_file=cfg.output_experiment_csv_file,
    )


if __name__ == "__main__":
    main()