"""Reusable functions for cleaning agricultural source data."""

from pathlib import Path

import pandas as pd


def load_agricultural_data(
    file_path: str | Path,
    encoding: str = "utf-8",
) -> pd.DataFrame:
    """Load agricultural source data without modifying its values.

    Parameters
    ----------
    file_path : str or Path
        Path to the original agricultural CSV file.
    encoding : str, default "utf-8"
        Character encoding of the source file.

    Returns
    -------
    pd.DataFrame
        Raw agricultural data with columns preserved as strings.
    """

    return pd.read_csv(
        file_path,
        sep=",",
        encoding=encoding,
        dtype=str,
        keep_default_na=False,
    )
def filter_agricultural_data(
    data: pd.DataFrame,
    province_id: str,
    crop: str,
    start_year: int,
    end_year: int,
) -> pd.DataFrame:
    """Filter agricultural data by province, crop and campaign years.

    Parameters
    ----------
    data : pd.DataFrame
        Raw agricultural source data.
    province_id : str
        Official province identifier.
    crop : str
        Crop category in the source dataset.
    start_year : int
        First campaign starting year, inclusive.
    end_year : int
        Last campaign starting year, inclusive.

    Returns
    -------
    pd.DataFrame
        Filtered agricultural observations.
    """

    if start_year > end_year:
        raise ValueError(
            "start_year must not exceed end_year."
        )

    years = pd.to_numeric(
        data["anio"],
        errors="coerce",
    )

    mask = (
        data["provincia_id"].eq(province_id)
        & data["cultivo"].str.strip().str.lower().eq(
            crop.strip().lower()
        )
        & years.between(start_year, end_year)
    )

    return data.loc[mask].copy().reset_index(drop=True)

def clean_agricultural_data(
    data: pd.DataFrame,
) -> pd.DataFrame:
    """Standardize agricultural data types and text values.

    Parameters
    ----------
    data : pd.DataFrame
        Filtered agricultural source data.

    Returns
    -------
    pd.DataFrame
        Cleaned agricultural observations.
    """

    cleaned = data.copy()

    text_columns = [
        "cultivo",
        "campania",
        "provincia",
        "provincia_id",
        "departamento",
        "departamento_id",
    ]

    numeric_columns = [
        "anio",
        "superficie_sembrada_ha",
        "superficie_cosechada_ha",
        "produccion_tm",
        "rendimiento_kgxha",
    ]

    # Standardize text and missing-value placeholders.
    for column in text_columns:
        cleaned[column] = (
            cleaned[column]
            .astype("string")
            .str.strip()
            .replace({
                "": pd.NA,
                "NULL": pd.NA,
            })
        )

    # Convert agricultural fields to numeric types.
    for column in numeric_columns:
        cleaned[column] = pd.to_numeric(
            cleaned[column],
            errors="raise",
        )

    # Standardize crop labels.
    cleaned["cultivo"] = (
        cleaned["cultivo"].str.lower()
    )

    # Sort observations chronologically by department.
    cleaned = cleaned.sort_values(
        ["departamento_id", "anio"]
    ).reset_index(drop=True)

    return cleaned


def validate_agricultural_data(
    data: pd.DataFrame,
) -> dict[str, int]:
    """Evaluate the quality of cleaned agricultural data.

    Parameters
    ----------
    data : pd.DataFrame
        Cleaned agricultural observations.

    Returns
    -------
    dict[str, int]
        Agricultural data quality indicators.
    """

    key_columns = [
        "cultivo",
        "campania",
        "provincia_id",
        "departamento_id",
    ]

    numeric_columns = [
        "anio",
        "superficie_sembrada_ha",
        "superficie_cosechada_ha",
        "produccion_tm",
        "rendimiento_kgxha",
    ]

    planted = data["superficie_sembrada_ha"]
    harvested = data["superficie_cosechada_ha"]
    production = data["produccion_tm"]
    reported_yield = data["rendimiento_kgxha"]

    valid_department_ids = (
        data["departamento_id"]
        .str.fullmatch(r"\d{5}")
        .fillna(False)
    )

    checks = {
        "total_observations": len(data),

        "unique_departments": int(
            data["departamento_id"].nunique()
        ),

        "missing_keys": int(
            data[key_columns].isna().any(axis=1).sum()
        ),

        "duplicate_keys": int(
            data.duplicated(
                subset=key_columns,
                keep=False,
            ).sum()
        ),

        "invalid_department_ids": int(
            (~valid_department_ids).sum()
        ),

        "missing_numeric_values": int(
            data[numeric_columns].isna().sum().sum()
        ),

        "negative_numeric_values": int(
            (data[numeric_columns] < 0).sum().sum()
        ),

        "zero_planted_area": int(
            (planted == 0).sum()
        ),

        "zero_harvested_area": int(
            (harvested == 0).sum()
        ),

        "zero_production": int(
            (production == 0).sum()
        ),

        "zero_reported_yield": int(
            (reported_yield == 0).sum()
        ),

        "harvested_exceeds_planted": int(
            (harvested > planted).sum()
        ),

        "production_without_harvest": int(
            ((production > 0) & (harvested == 0)).sum()
        ),

        "harvest_without_production": int(
            ((harvested > 0) & (production == 0)).sum()
        ),
    }

    return checks


