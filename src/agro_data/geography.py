"""Reusable functions for geographic data processing."""

import json
from pathlib import Path

import pandas as pd


def load_geographic_data(
    source_path: str | Path,
) -> pd.DataFrame:
    """Load and flatten raw Georef department data.

    Parameters
    ----------
    source_path : str or Path
        Path to the original Georef JSON file.

    Returns
    -------
    pd.DataFrame
        Geographic department records.
    """
    source_path = Path(source_path)

    with source_path.open("r", encoding="utf-8") as file:
        raw_data = json.load(file)

    if "departamentos" not in raw_data:
        raise ValueError(
            "Missing 'departamentos' in Georef data."
        )

    departments = raw_data["departamentos"]

    if not isinstance(departments, list) or not departments:
        raise ValueError(
            "Georef department data is invalid or empty."
        )

    return pd.json_normalize(departments)

def clean_geographic_data(
    data: pd.DataFrame,
) -> pd.DataFrame:
    """Standardize Georef department records."""

    required_columns = {
        "id",
        "nombre",
        "centroide.lat",
        "centroide.lon",
        "provincia.id",
        "provincia.nombre",
    }

    missing_columns = required_columns - set(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing geographic columns: {sorted(missing_columns)}"
        )

    geographic = data[
        [
            "id",
            "nombre",
            "centroide.lat",
            "centroide.lon",
            "provincia.id",
            "provincia.nombre",
        ]
    ].copy()

    geographic = geographic.rename(
        columns={
            "id": "departamento_id",
            "nombre": "departamento",
            "centroide.lat": "latitude",
            "centroide.lon": "longitude",
            "provincia.id": "provincia_id",
            "provincia.nombre": "provincia",
        }
    )

    geographic["departamento_id"] = (
        geographic["departamento_id"]
        .astype("string")
        .str.strip()
        .str.zfill(5)
    )

    geographic["provincia_id"] = (
        geographic["provincia_id"]
        .astype("string")
        .str.strip()
        .str.zfill(2)
    )

    for column in ["departamento", "provincia"]:
        geographic[column] = (
            geographic[column]
            .astype("string")
            .str.strip()
        )

    for column in ["latitude", "longitude"]:
        geographic[column] = pd.to_numeric(
            geographic[column],
            errors="raise",
        )

    return geographic.sort_values(
        "departamento_id"
    ).reset_index(drop=True)

def validate_geographic_data(
    data: pd.DataFrame,
) -> dict[str, int]:
    """Validate standardized Buenos Aires geographic data."""

    quality_report = {
        "total_records": len(data),
        "unique_department_ids": int(
            data["departamento_id"].nunique()
        ),
        "duplicate_department_ids": int(
            data["departamento_id"].duplicated().sum()
        ),
        "unique_department_names": int(
            data["departamento"].nunique()
        ),
        "missing_values": int(
            data.isna().sum().sum()
        ),
        "invalid_department_ids": int(
            (~data["departamento_id"]
             .str.fullmatch(r"06\d{3}", na=False)).sum()
        ),
        "invalid_province_ids": int(
            (~data["provincia_id"]
             .eq("06").fillna(False)).sum()
        ),
        "invalid_latitudes": int(
            (~data["latitude"].between(-90, 90)).sum()
        ),
        "invalid_longitudes": int(
            (~data["longitude"].between(-180, 180)).sum()
        ),
        "empty_department_names": int(
            data["departamento"].eq("").sum()
        ),
    }

    return quality_report
def harmonize_department_ids(
    data: pd.DataFrame,
) -> pd.DataFrame:
    """Harmonize agricultural department IDs with Georef.

    Historical identifier mappings are provisional and
    do not establish historical boundary equivalence.
    """

    agricultural = data.copy()

    identifier_mapping = {
        "06217": "06218",
    }

    agricultural["georef_department_id"] = (
        agricultural["departamento_id"]
        .astype("string")
        .str.strip()
        .str.zfill(5)
        .replace(identifier_mapping)
    )

    agricultural["geographic_id_harmonized"] = (
        agricultural["departamento_id"]
        .astype("string")
        .str.strip()
        .str.zfill(5)
        .ne(agricultural["georef_department_id"])
    )

    return agricultural

def integrate_agricultural_geography(
    agricultural: pd.DataFrame,
    geographic: pd.DataFrame,
) -> pd.DataFrame:
    """Integrate agricultural records with Georef data."""

    agricultural = harmonize_department_ids(
        agricultural
    )

    geographic_lookup = geographic[
        [
            "departamento_id",
            "departamento",
            "latitude",
            "longitude",
        ]
    ].rename(
        columns={
            "departamento_id": "georef_department_id",
            "departamento": "georef_department_name",
        }
    )

    integrated = agricultural.merge(
        geographic_lookup,
        on="georef_department_id",
        how="left",
        validate="many_to_one",
        indicator="geographic_match",
    )

    if len(integrated) != len(agricultural):
        raise ValueError(
            "Geographic integration changed the record count."
        )

    unmatched = integrated["geographic_match"].ne("both")

    if unmatched.any():
        unmatched_ids = (
            integrated.loc[
                unmatched, "georef_department_id"
            ]
            .drop_duplicates()
            .tolist()
        )

        raise ValueError(
            f"Unmatched geographic identifiers: {unmatched_ids}"
        )

    return integrated.drop(
        columns="geographic_match"
    )
