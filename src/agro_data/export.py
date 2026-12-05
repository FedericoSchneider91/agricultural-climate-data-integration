"""Export agricultural datasets and quality-control reports."""

import json
from pathlib import Path

import pandas as pd


def export_agricultural_data(
    cleaned_data: pd.DataFrame,
    quality_checks: dict,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    """Export cleaned agricultural data and its quality report."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    data_path = output_dir / "agricultural_clean.csv"
    report_path = output_dir / "agricultural_quality_report.json"

    cleaned_data.to_csv(
        data_path,
        index=False,
        encoding="utf-8",
    )

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(
            quality_checks,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return data_path, report_path