"""Reusable pipelines for agricultural and climate data processing."""

from pathlib import Path

import pandas as pd

from agro_data.cleaning import (
    load_agricultural_data,
    filter_agricultural_data,
    clean_agricultural_data,
    validate_agricultural_data,
)


def run_agricultural_pipeline(
    raw_path: str | Path,
    province_id: str,
    crop: str,
    start_year: int,
    end_year: int,
) -> tuple[pd.DataFrame, dict]:
    """Load, filter, clean and validate agricultural data."""

    raw_data = load_agricultural_data(raw_path)

    filtered_data = filter_agricultural_data(
        raw_data,
        province_id=province_id,
        crop=crop,
        start_year=start_year,
        end_year=end_year,
    )

    cleaned_data = clean_agricultural_data(filtered_data)

    quality_checks = validate_agricultural_data(cleaned_data)

    return cleaned_data, quality_checks