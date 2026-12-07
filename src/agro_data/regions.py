"""Reusable functions for ORA regional data processing."""

from pathlib import Path

import pandas as pd


REGION_CODES = {
    "Buenos Aires Norte": "PERG",
    "Buenos Aires Oeste": "TLAU",
    "Cuenca del Salado y Depresion de Laprida": "25MY",
    "Cuenca del Salado y Depresión de Laprida": "25MY",
    "Mar y Sierras": "BALC",
    "Buenos Aires Sudoeste": "BBLA",
}


def load_region_mapping(
    source_path: str | Path,
) -> pd.DataFrame:
    """Load the municipality-to-ORA regional mapping."""

    return pd.read_csv(
        source_path,
        dtype="string",
        encoding="utf-8-sig",
    )


def clean_region_mapping(
    data: pd.DataFrame,
) -> pd.DataFrame:
    """Standardize municipality identifiers and ORA regions."""

    required_columns = {
        "municipio_id",
        "municipio_nombre",
        "ora_zone",
        "assignment_status",
    }

    missing_columns = required_columns - set(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing regional columns: {sorted(missing_columns)}"
        )

    regions = data[
        [
            "municipio_id",
            "municipio_nombre",
            "ora_zone",
            "assignment_status",
        ]
    ].copy()

    for column in regions.columns:
        regions[column] = (
            regions[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    valid_ids = regions["municipio_id"].str.fullmatch(
        r"060\d{3}",
        na=False,
    )

    if not valid_ids.all():
        raise ValueError("Invalid municipality identifiers.")

    regions["georef_department_id"] = (
        regions["municipio_id"].str[:2]
        + regions["municipio_id"].str[3:]
    )

    regions = regions.rename(
        columns={"ora_zone": "region_name"}
    )

    regions["ora_zone"] = (
        regions["region_name"]
        .map(REGION_CODES)
        .astype("string")
    )

    regions["region_name"] = regions["region_name"].replace(
        "Cuenca del Salado y Depresion de Laprida",
        "Cuenca del Salado y Depresión de Laprida",
    )

    return regions.sort_values(
        "municipio_id"
    ).reset_index(drop=True)


def validate_region_mapping(
    data: pd.DataFrame,
) -> dict:
    """Validate municipality identifiers and regional assignments."""

    assigned = data["assignment_status"].eq(
        "working_assignment"
    ).fillna(False)

    unassigned = data["assignment_status"].eq(
        "unassigned"
    ).fillna(False)

    quality_report = {
        "total_records": len(data),
        "unique_municipalities": int(
            data["municipio_id"].nunique()
        ),
        "unique_ora_zones": int(
            data["ora_zone"].nunique()
        ),
        "assigned_municipalities": int(
            assigned.sum()
        ),
        "unassigned_municipalities": int(
            unassigned.sum()
        ),
        "duplicate_municipality_ids": int(
            data["municipio_id"].duplicated().sum()
        ),
        "duplicate_georef_ids": int(
            data["georef_department_id"].duplicated().sum()
        ),
        "missing_municipality_names": int(
            data["municipio_nombre"].isna().sum()
        ),
        "invalid_assignment_status": int(
            (~(assigned | unassigned)).sum()
        ),
        "invalid_assigned_regions": int(
            (
                assigned
                & data["ora_zone"].isna()
            ).sum()
        ),
        "invalid_unassigned_regions": int(
            (
                unassigned
                & data["region_name"].notna()
            ).sum()
        ),
    }

    error_keys = [
        "duplicate_municipality_ids",
        "duplicate_georef_ids",
        "missing_municipality_names",
        "invalid_assignment_status",
        "invalid_assigned_regions",
        "invalid_unassigned_regions",
    ]

    quality_report["passed"] = (
        len(data) > 0
        and all(
            quality_report[key] == 0
            for key in error_keys
        )
    )

    return quality_report


def integrate_agricultural_regions(
    agricultural: pd.DataFrame,
    regions: pd.DataFrame,
) -> pd.DataFrame:
    """Integrate agricultural records with validated ORA regions."""

    quality_report = validate_region_mapping(regions)

    if not quality_report["passed"]:
        raise ValueError(
            "Regional mapping failed validation."
        )

    if agricultural.empty:
        raise ValueError(
            "Agricultural dataset is empty."
        )

    agricultural = agricultural.copy()

    agricultural["georef_department_id"] = (
        agricultural["georef_department_id"]
        .astype("string")
        .str.strip()
    )

    valid_ids = agricultural[
        "georef_department_id"
    ].str.fullmatch(
        r"06\d{3}",
        na=False,
    )

    if not valid_ids.all():
        raise ValueError(
            "Invalid agricultural geographic identifiers."
        )

    regional_lookup = regions[
        [
            "georef_department_id",
            "municipio_id",
            "municipio_nombre",
            "region_name",
            "ora_zone",
            "assignment_status",
        ]
    ]

    integrated = agricultural.merge(
        regional_lookup,
        on="georef_department_id",
        how="left",
        validate="many_to_one",
        indicator="regional_match",
    )

    if len(integrated) != len(agricultural):
        raise ValueError(
            "Regional integration changed the record count."
        )

    unmatched = integrated["regional_match"].ne("both")

    if unmatched.any():
        unmatched_ids = (
            integrated.loc[
                unmatched, "georef_department_id"
            ]
            .drop_duplicates()
            .tolist()
        )

        raise ValueError(
            f"Unmatched regional identifiers: {unmatched_ids}"
        )

    return integrated.drop(
        columns="regional_match"
    )


