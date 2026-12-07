"""Reusable functions for NASA POWER rainfall acquisition."""

from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from agro_data.acquisition import download_file
import json
import re

import pandas as pd

def build_nasa_power_url(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    endpoint: str,
    parameters: str = "PRECTOTCORR",
    community: str = "AG",
    time_standard: str = "LST",
) -> str:
    """Build a NASA POWER daily point API request URL."""

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if start > end:
        raise ValueError("Start date cannot exceed end date.")

    query_parameters = {
        "parameters": parameters,
        "community": community,
        "longitude": longitude,
        "latitude": latitude,
        "start": start.strftime("%Y%m%d"),
        "end": end.strftime("%Y%m%d"),
        "format": "JSON",
        "time-standard": time_standard,
    }

    return f"{endpoint}?{urlencode(query_parameters)}"
def download_nasa_power_rainfall(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    endpoint: str,
    destination: str | Path,
    parameters: str = "PRECTOTCORR",
    community: str = "AG",
    time_standard: str = "LST",
    overwrite: bool = False,
    timeout: int = 120,
) -> Path:
    """Download and preserve a raw NASA POWER rainfall response."""

    url = build_nasa_power_url(
        latitude=latitude,
        longitude=longitude,
        start_date=start_date,
        end_date=end_date,
        endpoint=endpoint,
        parameters=parameters,
        community=community,
        time_standard=time_standard,
    )

    return download_file(
        url=url,
        destination=destination,
        overwrite=overwrite,
        timeout=timeout,
    )


def load_nasa_power_rainfall(
    file_path: str | Path,
) -> dict:
    """Load a raw NASA POWER JSON response."""

    file_path = Path(file_path)

    with file_path.open("r", encoding="utf-8") as file:
        raw_data = json.load(file)

    if not isinstance(raw_data, dict):
        raise ValueError(
            "NASA POWER response must be a JSON object."
        )

    return raw_data


def clean_nasa_power_rainfall(
    raw_data: dict,
    department_id: str,
    parameter: str = "PRECTOTCORR",
) -> pd.DataFrame:
    """Transform raw NASA POWER data into daily rainfall records."""

    if not isinstance(department_id, str) or not re.fullmatch(
        r"\d{5}", department_id
    ):
        raise ValueError(
            "Department ID must contain exactly five digits."
        )

    try:
        rainfall_values = raw_data["properties"]["parameter"][parameter]
        fill_value = raw_data["header"]["fill_value"]

    except (KeyError, TypeError) as error:
        raise ValueError(
            "Invalid NASA POWER rainfall response structure."
        ) from error

    if not isinstance(rainfall_values, dict) or not rainfall_values:
        raise ValueError(
            "NASA POWER response contains no daily rainfall records."
        )

    rainfall_df = pd.DataFrame(
        rainfall_values.items(),
        columns=["date", "rainfall_mm"],
    )

    rainfall_df["date"] = pd.to_datetime(
        rainfall_df["date"],
        format="%Y%m%d",
        errors="raise",
    )

    rainfall_df["rainfall_mm"] = pd.to_numeric(
        rainfall_df["rainfall_mm"],
        errors="raise",
    )

    rainfall_df["rainfall_mm"] = rainfall_df[
        "rainfall_mm"
    ].replace(fill_value, float("nan"))

    rainfall_df["georef_department_id"] = department_id

    rainfall_df = rainfall_df[
        ["georef_department_id", "date", "rainfall_mm"]
    ]

    return rainfall_df.sort_values("date").reset_index(drop=True)


def validate_rainfall_data(
    rainfall_df: pd.DataFrame,
    start_date: str,
    end_date: str,
) -> dict:
    """Validate daily rainfall data for a single department."""

    required_columns = {
        "georef_department_id",
        "date",
        "rainfall_mm",
    }

    missing_columns = required_columns.difference(
        rainfall_df.columns
    )

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if rainfall_df.empty:
        raise ValueError("Rainfall dataset is empty.")

    department_ids = rainfall_df["georef_department_id"]

    if (
        department_ids.isna().any()
        or department_ids.nunique() != 1
        or not department_ids.astype(str).str.fullmatch(
            r"\d{5}"
        ).all()
    ):
        raise ValueError(
            "Expected exactly one valid department ID."
        )

    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)

    if pd.isna(start) or pd.isna(end) or start > end:
        raise ValueError("Invalid validation date range.")

    expected_dates = pd.date_range(
        start=start,
        end=end,
        freq="D",
    )

    dates = pd.to_datetime(
        rainfall_df["date"],
        errors="coerce",
    )

    observed_dates = pd.DatetimeIndex(
        dates.dropna().unique()
    )

    rainfall = pd.to_numeric(
        rainfall_df["rainfall_mm"],
        errors="coerce",
    )

    report = {
        "georef_department_id": str(department_ids.iloc[0]),
        "total_observations": int(len(rainfall_df)),
        "expected_observations": int(len(expected_dates)),
        "first_date": (
            dates.min().strftime("%Y-%m-%d")
            if dates.notna().any()
            else None
        ),
        "last_date": (
            dates.max().strftime("%Y-%m-%d")
            if dates.notna().any()
            else None
        ),
        "duplicate_dates": int(
            dates.dropna().duplicated().sum()
        ),
        "missing_dates": int(
            len(expected_dates.difference(observed_dates))
        ),
        "unexpected_dates": int(
            len(observed_dates.difference(expected_dates))
        ),
        "invalid_dates": int(dates.isna().sum()),
        "missing_rainfall_values": int(
            rainfall.isna().sum()
        ),
        "negative_rainfall_values": int(
            (rainfall < 0).sum()
        ),
        "infinite_rainfall_values": int(
            rainfall.isin(
                [float("inf"), float("-inf")]
            ).sum()
        ),
        "zero_rainfall_days": int(
            (rainfall == 0).sum()
        ),
    }

    critical_checks = [
        "duplicate_dates",
        "missing_dates",
        "unexpected_dates",
        "invalid_dates",
        "missing_rainfall_values",
        "negative_rainfall_values",
        "infinite_rainfall_values",
    ]

    report["passed"] = (
        report["total_observations"]
        == report["expected_observations"]
        and all(
            report[check] == 0
            for check in critical_checks
        )
    )

    return report


def prepare_rainfall_locations(
    agricultural_data: pd.DataFrame,
) -> pd.DataFrame:
    """Extract unique geographic locations for rainfall acquisition."""

    required_columns = [
        "georef_department_id",
        "georef_department_name",
        "latitude",
        "longitude",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in agricultural_data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing geographic columns: {missing_columns}"
        )

    locations = agricultural_data[required_columns].copy()

    if locations.isna().any().any():
        raise ValueError("Geographic locations contain missing values.")

    locations["georef_department_id"] = (
        locations["georef_department_id"].astype(str).str.strip()
    )

    if not locations["georef_department_id"].str.fullmatch(
        r"\d{5}"
    ).all():
        raise ValueError("Invalid Georef department identifiers.")

    locations["latitude"] = pd.to_numeric(
        locations["latitude"], errors="raise"
    )

    locations["longitude"] = pd.to_numeric(
        locations["longitude"], errors="raise"
    )

    if not locations["latitude"].between(-90, 90).all():
        raise ValueError("Invalid latitude values.")

    if not locations["longitude"].between(-180, 180).all():
        raise ValueError("Invalid longitude values.")

    locations = locations.drop_duplicates()

    if locations["georef_department_id"].duplicated().any():
        raise ValueError(
            "Conflicting geographic information for the same department."
        )

    if locations.empty:
        raise ValueError("No geographic locations available.")

    return locations.sort_values(
        "georef_department_id"
    ).reset_index(drop=True)


def download_rainfall_batch(
    agricultural_data: pd.DataFrame,
    start_date: str,
    end_date: str,
    endpoint: str,
    destination_dir: str | Path,
    parameters: str = "PRECTOTCORR",
    community: str = "AG",
    time_standard: str = "LST",
    overwrite: bool = False,
    timeout: int = 180,
) -> dict:
    """Download NASA POWER rainfall for unique geographic locations."""

    locations = prepare_rainfall_locations(
        agricultural_data
    )

    destination_dir = Path(destination_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "total_locations": len(locations),
        "downloaded": [],
        "skipped": [],
        "failed": [],
    }

    for position, location in enumerate(
        locations.itertuples(index=False),
        start=1,
    ):
        department_id = location.georef_department_id
        department_name = location.georef_department_name

        destination = destination_dir / f"{department_id}.json"

        print(
            f"[{position}/{len(locations)}] "
            f"{department_name} ({department_id})"
        )

        if destination.exists() and not overwrite:
            report["skipped"].append(department_id)
            print("  Existing file reused.")
            continue

        try:
            download_nasa_power_rainfall(
                latitude=location.latitude,
                longitude=location.longitude,
                start_date=start_date,
                end_date=end_date,
                endpoint=endpoint,
                parameters=parameters,
                community=community,
                time_standard=time_standard,
                destination=destination,
                overwrite=overwrite,
                timeout=timeout,
            )

            report["downloaded"].append(department_id)
            print("  Download completed.")

        except Exception as error:
            report["failed"].append({
                "georef_department_id": department_id,
                "error": str(error),
            })

            print(f"  Download failed: {error}")

    report["downloaded_count"] = len(report["downloaded"])
    report["skipped_count"] = len(report["skipped"])
    report["failed_count"] = len(report["failed"])
    report["passed"] = report["failed_count"] == 0

    return report


def process_rainfall_batch(
    agricultural_data: pd.DataFrame,
    source_dir: str | Path,
    start_date: str,
    end_date: str,
) -> tuple[pd.DataFrame, dict]:
    """Clean and validate rainfall data for all expected locations."""

    locations = prepare_rainfall_locations(
        agricultural_data
    )

    source_dir = Path(source_dir)

    expected_days = len(
        pd.date_range(
            start=start_date,
            end=end_date,
            freq="D",
        )
    )

    cleaned_frames = []
    location_reports = []
    failed_locations = []

    for location in locations.itertuples(index=False):
        department_id = location.georef_department_id
        file_path = source_dir / f"{department_id}.json"

        try:
            raw_data = load_nasa_power_rainfall(
                file_path
            )

            cleaned_data = clean_nasa_power_rainfall(
                raw_data,
                department_id=department_id,
            )

            quality_report = validate_rainfall_data(
                cleaned_data,
                start_date=start_date,
                end_date=end_date,
            )

            location_reports.append({
                **quality_report,
                "georef_department_id": department_id,
            })

            if quality_report["passed"]:
                cleaned_frames.append(cleaned_data)

            else:
                failed_locations.append({
                    "georef_department_id": department_id,
                    "error": "Rainfall validation failed",
                })

        except (OSError, ValueError, KeyError, TypeError) as error:
            failed_locations.append({
                "georef_department_id": department_id,
                "error": str(error),
            })

    if cleaned_frames:
        consolidated_data = pd.concat(
            cleaned_frames,
            ignore_index=True,
        )

        consolidated_data = consolidated_data.sort_values(
            ["georef_department_id", "date"]
        ).reset_index(drop=True)

    else:
        consolidated_data = pd.DataFrame(
            columns=[
                "georef_department_id",
                "date",
                "rainfall_mm",
            ]
        )

    duplicate_keys = int(
        consolidated_data.duplicated(
            subset=["georef_department_id", "date"]
        ).sum()
    )

    report = {
        "expected_locations": len(locations),
        "processed_locations": len(cleaned_frames),
        "failed_locations_count": len(failed_locations),
        "expected_observations": (
            len(locations) * expected_days
        ),
        "total_observations": len(consolidated_data),
        "duplicate_keys": duplicate_keys,
        "location_reports": location_reports,
        "failed_locations": failed_locations,
    }

    report["passed"] = (
        report["failed_locations_count"] == 0
        and report["processed_locations"]
        == report["expected_locations"]
        and report["total_observations"]
        == report["expected_observations"]
        and report["duplicate_keys"] == 0
    )

    return consolidated_data, report


