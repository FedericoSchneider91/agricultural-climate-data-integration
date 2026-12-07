"""Export datasets and quality-control reports."""

import json
from pathlib import Path

import pandas as pd


def _export_dataset_and_report(
    data: pd.DataFrame,
    quality_checks: dict,
    output_dir: str | Path,
    data_filename: str,
    report_filename: str,
) -> tuple[Path, Path]:
    """Export a dataset and its quality-control report."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    data_path = output_dir / data_filename
    report_path = output_dir / report_filename

    data.to_csv(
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


def export_agricultural_data(
    cleaned_data: pd.DataFrame,
    quality_checks: dict,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    """Export cleaned agricultural data and its quality report."""

    return _export_dataset_and_report(
        cleaned_data,
        quality_checks,
        output_dir,
        data_filename="agricultural_clean.csv",
        report_filename="agricultural_quality_report.json",
    )


def export_geographic_data(
    integrated_data: pd.DataFrame,
    quality_checks: dict,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    """Export geographically integrated data and its quality report."""

    return _export_dataset_and_report(
        integrated_data,
        quality_checks,
        output_dir,
        data_filename="agricultural_geographic.csv",
        report_filename="geographic_quality_report.json",
    )


def export_rainfall_data(
    rainfall_data: pd.DataFrame,
    quality_report: dict,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    """Export validated rainfall data and its quality report."""

    if quality_report.get("passed") is not True:
        raise ValueError(
            "Cannot export rainfall data that failed validation."
        )

    if rainfall_data.empty:
        raise ValueError(
            "Cannot export an empty rainfall dataset."
        )

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    data_path = output_dir / "rainfall_clean.csv"
    report_path = output_dir / "rainfall_quality_report.json"

    rainfall_data.to_csv(
        data_path,
        index=False,
        encoding="utf-8",
    )

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(
            quality_report,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return data_path, report_path


def export_calendar_data(
    calendar_data: pd.DataFrame,
    quality_report: dict,
    output_dir: str | Path,
    calendar_type: str,
) -> tuple[Path, Path]:
    """Export validated campaign calendars and their quality report."""

    if calendar_type not in {"historical", "study"}:
        raise ValueError(
            "Calendar type must be 'historical' or 'study'."
        )

    if quality_report.get("passed") is not True:
        raise ValueError(
            "Cannot export calendar data that failed validation."
        )

    if calendar_data.empty:
        raise ValueError(
            "Cannot export an empty calendar dataset."
        )

    return _export_dataset_and_report(
        calendar_data,
        quality_report,
        output_dir,
        data_filename=f"{calendar_type}_calendars.csv",
        report_filename=(
            f"{calendar_type}_calendar_quality_report.json"
        ),
    )



def export_regional_data(
    integrated_data: pd.DataFrame,
    quality_report: dict,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    """Export regionally integrated data and its quality report."""

    if quality_report.get("passed") is not True:
        raise ValueError(
            "Cannot export regional data that failed validation."
        )

    if integrated_data.empty:
        raise ValueError(
            "Cannot export an empty regional dataset."
        )

    return _export_dataset_and_report(
        integrated_data,
        quality_report,
        output_dir,
        data_filename="agricultural_regional.csv",
        report_filename="regional_quality_report.json",
    )

