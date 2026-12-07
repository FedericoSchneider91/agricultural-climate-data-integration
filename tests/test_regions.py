"""Tests for ORA regional data processing."""

import pandas as pd
import pytest

from agro_data.regions import (
    load_region_mapping,
    clean_region_mapping,
    validate_region_mapping,
    integrate_agricultural_regions,
)


@pytest.fixture
def raw_regions():
    """Provide representative regional reference records."""

    return pd.DataFrame(
        {
            "municipio_id": [
                "060007",
                "060014",
                "060028",
            ],
            "municipio_nombre": [
                "Adolfo Alsina",
                "Adolfo Gonzales Chaves",
                "Almirante Brown",
            ],
            "ora_zone": [
                "Buenos Aires Oeste",
                "Cuenca del Salado y Depresion de Laprida",
                None,
            ],
            "assignment_status": [
                "working_assignment",
                "working_assignment",
                "unassigned",
            ],
        }
    )


@pytest.fixture
def clean_regions(raw_regions):
    """Provide standardized regional records."""

    return clean_region_mapping(raw_regions)


@pytest.fixture
def agricultural_data():
    """Provide representative agricultural observations."""

    return pd.DataFrame(
        {
            "georef_department_id": [
                "06007",
                "06007",
                "06014",
                "06028",
            ],
            "anio": [
                2010,
                2011,
                2010,
                2010,
            ],
        }
    )


def test_load_region_mapping(raw_regions, tmp_path):

    source_path = tmp_path / "regions.csv"

    raw_regions.to_csv(source_path, index=False)

    loaded = load_region_mapping(source_path)

    assert len(loaded) == 3
    assert loaded.loc[0, "municipio_id"] == "060007"


def test_clean_region_mapping(clean_regions):

    assert len(clean_regions) == 3

    assert (
        clean_regions.loc[0, "georef_department_id"]
        == "06007"
    )

    assert clean_regions.loc[0, "ora_zone"] == "TLAU"
    assert clean_regions.loc[1, "ora_zone"] == "25MY"

    assert (
        clean_regions.loc[1, "region_name"]
        == "Cuenca del Salado y Depresión de Laprida"
    )

    assert pd.isna(clean_regions.loc[2, "ora_zone"])


def test_missing_region_column(raw_regions):

    invalid = raw_regions.drop(columns="ora_zone")

    with pytest.raises(ValueError):
        clean_region_mapping(invalid)


def test_invalid_municipality_id(raw_regions):

    invalid = raw_regions.copy()
    invalid.loc[0, "municipio_id"] = "123"

    with pytest.raises(ValueError):
        clean_region_mapping(invalid)


def test_validate_region_mapping(clean_regions):

    report = validate_region_mapping(clean_regions)

    assert report["passed"] is True
    assert report["total_records"] == 3
    assert report["unique_municipalities"] == 3
    assert report["unique_ora_zones"] == 2
    assert report["assigned_municipalities"] == 2
    assert report["unassigned_municipalities"] == 1


def test_duplicate_municipality_ids(clean_regions):

    invalid = pd.concat(
        [clean_regions, clean_regions.iloc[[0]]],
        ignore_index=True,
    )

    report = validate_region_mapping(invalid)

    assert report["passed"] is False
    assert report["duplicate_municipality_ids"] == 1
    assert report["duplicate_georef_ids"] == 1


def test_unknown_region(raw_regions):

    invalid = raw_regions.copy()
    invalid.loc[0, "ora_zone"] = "Unknown region"

    cleaned = clean_region_mapping(invalid)
    report = validate_region_mapping(cleaned)

    assert report["passed"] is False
    assert report["invalid_assigned_regions"] == 1


def test_invalid_assignment_status(clean_regions):

    invalid = clean_regions.copy()
    invalid.loc[0, "assignment_status"] = "unknown"

    report = validate_region_mapping(invalid)

    assert report["passed"] is False
    assert report["invalid_assignment_status"] == 1


def test_missing_municipality_name(clean_regions):

    invalid = clean_regions.copy()
    invalid.loc[0, "municipio_nombre"] = pd.NA

    report = validate_region_mapping(invalid)

    assert report["passed"] is False
    assert report["missing_municipality_names"] == 1


def test_invalid_unassigned_region(raw_regions):

    invalid = raw_regions.copy()
    invalid.loc[2, "ora_zone"] = "Buenos Aires Norte"

    cleaned = clean_region_mapping(invalid)
    report = validate_region_mapping(cleaned)

    assert report["passed"] is False
    assert report["invalid_unassigned_regions"] == 1


def test_integrate_agricultural_regions(
    agricultural_data,
    clean_regions,
):

    integrated = integrate_agricultural_regions(
        agricultural_data,
        clean_regions,
    )

    assert len(integrated) == len(agricultural_data)
    assert integrated["municipio_id"].nunique() == 3

    assert integrated.loc[0, "ora_zone"] == "TLAU"
    assert integrated.loc[1, "ora_zone"] == "TLAU"
    assert integrated.loc[2, "ora_zone"] == "25MY"

    assert pd.isna(integrated.loc[3, "ora_zone"])

    assert (
        integrated.loc[3, "assignment_status"]
        == "unassigned"
    )


def test_unmatched_regional_identifier(
    agricultural_data,
    clean_regions,
):

    invalid = agricultural_data.copy()
    invalid.loc[0, "georef_department_id"] = "06999"

    with pytest.raises(ValueError):
        integrate_agricultural_regions(
            invalid,
            clean_regions,
        )


def test_invalid_agricultural_identifier(
    agricultural_data,
    clean_regions,
):

    invalid = agricultural_data.copy()
    invalid.loc[0, "georef_department_id"] = "123"

    with pytest.raises(ValueError):
        integrate_agricultural_regions(
            invalid,
            clean_regions,
        )


def test_empty_agricultural_dataset(
    agricultural_data,
    clean_regions,
):

    with pytest.raises(ValueError):
        integrate_agricultural_regions(
            agricultural_data.iloc[0:0],
            clean_regions,
        )


def test_integration_rejects_invalid_mapping(
    agricultural_data,
    clean_regions,
):

    invalid = pd.concat(
        [clean_regions, clean_regions.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError):
        integrate_agricultural_regions(
            agricultural_data,
            invalid,
        )


