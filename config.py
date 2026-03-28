from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class AppConfig:
    # Excel file containing experiment paths
    excel_file: str = r"./LinktoExperiments.xlsx"
    experiment_path_column: str = "experiment_path"

    # Candidate samples to check dynamically
    sample_names: List[str] = field(default_factory=lambda: ["Sample 1", "Sample 2"])

    # Sample -> run mapping
    sample_run_map: Dict[str, str] = field(default_factory=lambda: {
        "Sample 1": "S1 V1 2uL",
        "Sample 2": "S2 V1 2uL",
    })

    # Conditions
    conditions: List[str] = field(default_factory=lambda: ["Stained", "Unstained"])

    # -----------------------------
    # FILENAMES FOR STAINED
    # -----------------------------
    stained_a2_filename: str = "deflection_summary_a2_quad_gate.csv"
    stained_b1_filename: str = "deflection_summary_b1_quad_gate.csv"
    stained_c0_filename: str = "deflection_summary_c0_quad_gate.csv"
    stained_slope_filename: str = "deflection_summary_slope_inverted_gate.csv"
    stained_intercept_filename: str = "deflection_summary_intercept_gate.csv"

    # -----------------------------
    # FILENAMES FOR UNSTAINED / CONTROL
    # -----------------------------
    unstained_a2_filename: str = "deflection_summary_a2_quad_gate_control.csv"
    unstained_b1_filename: str = "deflection_summary_b1_quad_gate_control.csv"
    unstained_c0_filename: str = "deflection_summary_c0_quad_gate_control.csv"
    unstained_slope_filename: str = "deflection_summary_slope_inverted_gate_control.csv"
    unstained_intercept_filename: str = "deflection_summary_intercept_gate_control.csv"

    # -----------------------------
    # COLUMN NAMES INSIDE FILES
    # Change these if your actual CSV column names differ
    # -----------------------------
    a2_value_column: str = "a2_quad"
    b1_value_column: str = "b1_quad"
    c0_value_column: str = "c0_quad"
    slope_value_column: str = "slope_inverted"
    intercept_value_column: str = "intercept"

    # Outputs: cell-level master dataset
    output_cell_excel_file: str = r"./cell_level_master_dataset.xlsx"
    output_cell_csv_file: str = r"./cell_level_master_dataset.csv"

    # Outputs: experiment-level summary dataset
    output_experiment_excel_file: str = r"./experiment_level_summary_dataset.xlsx"
    output_experiment_csv_file: str = r"./experiment_level_summary_dataset.csv"