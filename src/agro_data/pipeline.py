"""Reusable pipelines for agricultural and climate data processing."""

from pathlib import Path

import pandas as pd

from agro_data.rainfall import (
    download_rainfall_batch,
    process_rainfall_batch,
)

from agro_data.cleaning import (
    load_agricultural_data,
    filter_agricultural_data,
    clean_agricultural_data,
    validate_agricultural_data,
)

from agro_data.geography import (
    load_geographic_data,
    clean_geographic_data,
    validate_geographic_data,
    integrate_agricultural_geography,
)

from agro_data.calendars import (
    load_reference_calendars,
    generate_campaign_calendars,
    calculate_period_durations,
    validate_campaign_calendars,
)

from agro_data.regions import (
    load_region_mapping,
    clean_region_mapping,
    validate_region_mapping,
    integrate_agricultural_regions,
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


def run_geographic_pipeline(
    agricultural_data: pd.DataFrame,
    geographic_path: str | Path,
) -> tuple[pd.DataFrame, dict]:
    """Load, clean, validate and integrate geographic data."""

    raw_geographic_data = load_geographic_data(
        geographic_path
    )

    cleaned_geographic_data = clean_geographic_data(
        raw_geographic_data
    )

    quality_checks = validate_geographic_data(
        cleaned_geographic_data
    )

    integrated_data = integrate_agricultural_geography(
        agricultural_data,
        cleaned_geographic_data,
    )

    return integrated_data, quality_checks


def run_rainfall_pipeline(
    agricultural_data: pd.DataFrame,
    start_date: str,
    end_date: str,
    endpoint: str,
    destination_dir: str | Path,
    parameters: str,
    community: str,
    time_standard: str,
    overwrite: bool = False,
    timeout: int = 180,
) -> tuple[pd.DataFrame, dict]:
    """Download, clean, validate and consolidate rainfall data."""

    download_report = download_rainfall_batch(
        agricultural_data=agricultural_data,
        start_date=start_date,
        end_date=end_date,
        endpoint=endpoint,
        destination_dir=destination_dir,
        parameters=parameters,
        community=community,
        time_standard=time_standard,
        overwrite=overwrite,
        timeout=timeout,
    )

    if not download_report["passed"]:
        raise RuntimeError(
            "Rainfall acquisition failed for one or more locations."
        )

    rainfall_data, quality_report = process_rainfall_batch(
        agricultural_data=agricultural_data,
        source_dir=destination_dir,
        start_date=start_date,
        end_date=end_date,
    )

    quality_report["download_report"] = download_report

    return rainfall_data, quality_report


def run_calendar_pipeline(
    reference_path: str | Path,
    start_year: int,
    end_year: int,
) -> tuple[pd.DataFrame, dict]:
    """Generate and validate regional soybean campaign calendars."""

    reference_calendars = load_reference_calendars(
        reference_path
    )

    campaign_calendars = generate_campaign_calendars(
        reference_calendars,
        start_year=start_year,
        end_year=end_year,
    )

    campaign_calendars = calculate_period_durations(
        campaign_calendars
    )

    validate_campaign_calendars(
        campaign_calendars,
        start_year=start_year,
        end_year=end_year,
    )

    quality_report = {
        "passed": True,
        "start_year": start_year,
        "end_year": end_year,
        "total_records": len(campaign_calendars),
        "unique_campaigns": int(
            campaign_calendars["campania"].nunique()
        ),
        "unique_ora_zones": int(
            campaign_calendars["ora_zone"].nunique()
        ),
        "duplicate_keys": int(
            campaign_calendars.duplicated(
                ["campania", "ora_zone"]
            ).sum()
        ),
        "missing_values": int(
            campaign_calendars.isna().sum().sum()
        ),
    }

    return campaign_calendars, quality_report


def run_regional_pipeline(
    agricultural_data: pd.DataFrame,
    mapping_path: str | Path,
) -> tuple[pd.DataFrame, dict]:
    """Load, clean, validate and integrate regional assignments."""

    raw_mapping = load_region_mapping(
        mapping_path
    )

    cleaned_mapping = clean_region_mapping(
        raw_mapping
    )

    mapping_report = validate_region_mapping(
        cleaned_mapping
    )

    if not mapping_report["passed"]:
        raise ValueError(
            "Regional mapping failed quality control."
        )

    integrated_data = integrate_agricultural_regions(
        agricultural_data,
        cleaned_mapping,
    )

    assigned = integrated_data[
        "assignment_status"
    ].eq("working_assignment")

    unassigned = integrated_data[
        "assignment_status"
    ].eq("unassigned")

    quality_report = {
        "passed": True,
        "mapping_report": mapping_report,
        "input_observations": len(agricultural_data),
        "output_observations": len(integrated_data),
        "unique_municipalities": int(
            integrated_data["municipio_id"].nunique()
        ),
        "assigned_municipalities": int(
            integrated_data.loc[
                assigned, "municipio_id"
            ].nunique()
        ),
        "unassigned_municipalities": int(
            integrated_data.loc[
                unassigned, "municipio_id"
            ].nunique()
        ),
        "assigned_observations": int(
            assigned.sum()
        ),
        "unassigned_observations": int(
            unassigned.sum()
        ),
        "unique_ora_zones": int(
            integrated_data["ora_zone"].nunique()
        ),
    }

    return integrated_data, quality_report


