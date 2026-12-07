"""Reference calendar loading and campaign date generation."""

from datetime import date
from pathlib import Path

import pandas as pd


DATE_COLUMNS = [
    "crop_start",
    "crop_end",
    "D_start",
    "D_end",
    "E_start",
    "E_end",
]

REQUIRED_COLUMNS = ["ora_zone", *DATE_COLUMNS]

EXPECTED_ZONES = {"25MY", "BALC", "BBLA", "PERG", "TLAU"}


def load_reference_calendars(
    file_path: str | Path,
) -> pd.DataFrame:
    """Load and validate soybean reference calendars."""
    calendars = pd.read_csv(file_path, dtype=str)

    validate_reference_calendars(calendars)

    return calendars


def validate_reference_calendars(
    calendars: pd.DataFrame,
) -> None:
    """Validate reference calendar structure and boundaries."""
    missing_columns = set(REQUIRED_COLUMNS) - set(calendars.columns)

    if missing_columns:
        raise ValueError(
            f"Missing calendar columns: {sorted(missing_columns)}"
        )

    if calendars[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("Reference calendars contain missing values.")

    if calendars["ora_zone"].duplicated().any():
        raise ValueError("Duplicate ORA zones found.")

    if set(calendars["ora_zone"]) != EXPECTED_ZONES:
        raise ValueError("Unexpected or missing ORA zones.")

    for _, row in calendars.iterrows():
        dates = {}

        for column in DATE_COLUMNS:
            month, day = map(int, row[column].split("-"))

            year = 2019 if month >= 7 else 2020

            dates[column] = date(year, month, day)

        if not (
            dates["crop_start"]
            <= dates["D_start"]
            <= dates["D_end"]
            < dates["E_start"]
            <= dates["E_end"]
            <= dates["crop_end"]
        ):
            raise ValueError(
                f"Invalid calendar boundaries for {row['ora_zone']}."
            )

def generate_campaign_calendars(
    reference_calendars: pd.DataFrame,
    start_year: int,
    end_year: int,
) -> pd.DataFrame:
    """Generate campaign-specific calendars from regional references."""
    if start_year > end_year:
        raise ValueError(
            "start_year must be less than or equal to end_year."
        )

    validate_reference_calendars(reference_calendars)

    records = []

    for year in range(start_year, end_year + 1):
        campaign = f"{year}/{(year + 1) % 100:02d}"

        for _, row in reference_calendars.iterrows():
            record = {
                "campania": campaign,
                "ora_zone": row["ora_zone"],
            }

            for column in DATE_COLUMNS:
                month, day = map(int, row[column].split("-"))

                calendar_year = year if month >= 7 else year + 1

                record[column] = date(
                    calendar_year, month, day
                )

            records.append(record)

    calendars = pd.DataFrame(records)

    for column in DATE_COLUMNS:
        calendars[column] = pd.to_datetime(calendars[column])

    return calendars

def calculate_period_durations(
    calendars: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate inclusive durations for C, N, D and E."""
    result = calendars.copy()

    result["C_duration_days"] = (
        result["crop_end"] - result["crop_start"]
    ).dt.days + 1

    result["D_duration_days"] = (
        result["D_end"] - result["D_start"]
    ).dt.days + 1

    result["E_duration_days"] = (
        result["E_end"] - result["E_start"]
    ).dt.days + 1

    result["N_duration_days"] = (
        result["C_duration_days"]
        - result["D_duration_days"]
        - result["E_duration_days"]
    )

    return result


def validate_campaign_calendars(
    calendars: pd.DataFrame,
    start_year: int,
    end_year: int,
) -> None:
    """Validate generated campaign calendars and period durations."""
    if start_year > end_year:
        raise ValueError("Invalid campaign year range.")

    duration_columns = [
        "C_duration_days",
        "N_duration_days",
        "D_duration_days",
        "E_duration_days",
    ]

    required_columns = [
        "campania",
        "ora_zone",
        *DATE_COLUMNS,
        *duration_columns,
    ]

    missing_columns = set(required_columns) - set(calendars.columns)

    if missing_columns:
        raise ValueError(
            f"Missing columns: {sorted(missing_columns)}"
        )

    if calendars[required_columns].isna().any().any():
        raise ValueError("Campaign calendars contain missing values.")

    if calendars.duplicated(["campania", "ora_zone"]).any():
        raise ValueError("Duplicate campaign-zone records.")

    expected_keys = {
        (f"{year}/{(year + 1) % 100:02d}", zone)
        for year in range(start_year, end_year + 1)
        for zone in EXPECTED_ZONES
    }

    actual_keys = set(
        zip(calendars["campania"], calendars["ora_zone"])
    )

    if actual_keys != expected_keys:
        raise ValueError("Missing or unexpected campaign-zone records.")

    valid_boundaries = (
        (calendars["crop_start"] <= calendars["D_start"])
        & (calendars["D_start"] <= calendars["D_end"])
        & (calendars["D_end"] < calendars["E_start"])
        & (calendars["E_start"] <= calendars["E_end"])
        & (calendars["E_end"] <= calendars["crop_end"])
    )

    if not valid_boundaries.all():
        raise ValueError("Invalid or overlapping calendar boundaries.")

    for _, row in calendars.iterrows():
        year = int(row["campania"].split("/")[0])

        for column in DATE_COLUMNS:
            value = row[column]
            expected_year = year if value.month >= 7 else year + 1

            if value.year != expected_year:
                raise ValueError("Incorrect campaign calendar year.")

    if (calendars[duration_columns] <= 0).any().any():
        raise ValueError("Non-positive period duration detected.")

    expected_durations = calculate_period_durations(calendars)

    if not (
        calendars[duration_columns]
        == expected_durations[duration_columns]
    ).all().all():
        raise ValueError("Incorrect period durations.")

    valid_partition = (
        calendars["C_duration_days"]
        == calendars["N_duration_days"]
        + calendars["D_duration_days"]
        + calendars["E_duration_days"]
    )

    if not valid_partition.all():
        raise ValueError("Period durations do not match crop cycle.")


def build_municipality_calendar(
    agricultural_data: pd.DataFrame,
    calendars: pd.DataFrame,
) -> pd.DataFrame:
    """Assign regional campaign calendars to municipalities."""

    required_columns = {
        "georef_department_id",
        "ora_zone",
    }

    missing_columns = (
        required_columns - set(agricultural_data.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing agricultural columns: {sorted(missing_columns)}"
        )

    municipalities = (
        agricultural_data[
            ["georef_department_id", "ora_zone"]
        ]
        .dropna()
        .drop_duplicates()
        .copy()
    )

    municipalities = municipalities[
        municipalities["ora_zone"].isin(
            calendars["ora_zone"]
        )
    ]

    if municipalities.empty:
        raise ValueError(
            "No municipalities with valid regional calendars."
        )

    if municipalities["georef_department_id"].duplicated().any():
        raise ValueError(
            "Municipalities have conflicting ORA assignments."
        )

    result = municipalities.merge(
        calendars,
        on="ora_zone",
        how="inner",
    )

    for column in DATE_COLUMNS:
        result[column] = pd.to_datetime(
            result[column],
            errors="raise",
        )

    if result.duplicated(
        ["georef_department_id", "campania"]
    ).any():
        raise ValueError(
            "Duplicate municipality-campaign calendars."
        )

    return result.sort_values(
        ["georef_department_id", "campania"]
    ).reset_index(drop=True)

