import json

import pandas as pd
import pytest

from agro_data.geography import (
    load_geographic_data,
    clean_geographic_data,
    validate_geographic_data,
    harmonize_department_ids,
    integrate_agricultural_geography,
)


@pytest.fixture
def sample_geographic_data():
    """Return synthetic Georef department data."""

    return {
        "cantidad": 2,
        "departamentos": [
            {
                "id": "06007",
                "nombre": "Adolfo Alsina",
                "centroide": {
                    "lat": -37.196762,
                    "lon": -63.056055,
                },
                "provincia": {
                    "id": "06",
                    "nombre": "Buenos Aires",
                },
            },
            {
                "id": "06218",
                "nombre": "Chascomús",
                "centroide": {
                    "lat": -35.618688,
                    "lon": -57.903981,
                },
                "provincia": {
                    "id": "06",
                    "nombre": "Buenos Aires",
                },
            },
        ],
        "inicio": 0,
        "total": 2,
    }


@pytest.fixture
def sample_agricultural_data():
    """Return synthetic agricultural records."""

    return pd.DataFrame(
        {
            "departamento_id": [
                "06007",
                "06217",
                "06007",
            ],
            "departamento": [
                "Adolfo Alsina",
                "Chascomús",
                "Adolfo Alsina",
            ],
            "provincia_id": ["06", "06", "06"],
            "provincia": ["Buenos Aires"] * 3,
            "campania": [
                "2010/2011",
                "2010/2011",
                "2011/2012",
            ],
            "cultivo": ["soja 1ra"] * 3,
        }
    )


def test_load_geographic_data(tmp_path, sample_geographic_data):
    """Verify that geographic JSON data can be loaded."""

    file_path = tmp_path / "geographic_sample.json"

    file_path.write_text(
        json.dumps(sample_geographic_data),
        encoding="utf-8",
    )

    loaded = load_geographic_data(file_path)

    cleaned = clean_geographic_data(loaded)

    assert len(cleaned) == 2


def test_clean_geographic_data(sample_geographic_data):
    """Verify geographic field transformation."""

    cleaned = clean_geographic_data(
        pd.json_normalize(
            sample_geographic_data["departamentos"]
        )
    )


    assert len(cleaned) == 2

    assert cleaned["departamento_id"].tolist() == [
        "06007",
        "06218",
    ]

    assert cleaned["provincia_id"].tolist() == ["06", "06"]

    assert cleaned["latitude"].notna().all()
    assert cleaned["longitude"].notna().all()

    assert pd.api.types.is_numeric_dtype(cleaned["latitude"])
    assert pd.api.types.is_numeric_dtype(cleaned["longitude"])


def test_validate_geographic_data(sample_geographic_data):
    """Verify geographic data quality indicators."""

    cleaned = clean_geographic_data(
    pd.json_normalize(
        sample_geographic_data["departamentos"]
    )
)

    report = validate_geographic_data(cleaned)

    assert report["total_records"] == 2
    assert report["unique_department_ids"] == 2
    assert report["duplicate_department_ids"] == 0
    assert report["unique_department_names"] == 2
    assert report["missing_values"] == 0
    assert report["invalid_department_ids"] == 0
    assert report["invalid_province_ids"] == 0
    assert report["invalid_latitudes"] == 0
    assert report["invalid_longitudes"] == 0
    assert report["empty_department_names"] == 0


def test_harmonize_department_ids(sample_agricultural_data):
    """Verify historical identifier harmonization."""

    harmonized = harmonize_department_ids(
        sample_agricultural_data
    )

    assert len(harmonized) == 3

    assert harmonized["departamento_id"].tolist() == [
        "06007",
        "06217",
        "06007",
    ]

    assert harmonized["georef_department_id"].tolist() == [
        "06007",
        "06218",
        "06007",
    ]

    assert harmonized["geographic_id_harmonized"].tolist() == [
        False,
        True,
        False,
    ]

    assert "georef_department_id" not in sample_agricultural_data.columns


def test_integrate_agricultural_geography(
    sample_agricultural_data,
    sample_geographic_data,
):
    """Verify agricultural and geographic integration."""

    geographic = clean_geographic_data(
        pd.json_normalize(
            sample_geographic_data["departamentos"]
        )
    )

    integrated = integrate_agricultural_geography(
        sample_agricultural_data,
        geographic,
    )

    assert len(integrated) == len(sample_agricultural_data)

    assert integrated["georef_department_id"].nunique() == 2

    assert integrated["latitude"].notna().all()
    assert integrated["longitude"].notna().all()

    assert integrated["geographic_id_harmonized"].sum() == 1

    chascomus = integrated.loc[
        integrated["departamento_id"] == "06217"
    ].iloc[0]

    assert chascomus["georef_department_id"] == "06218"
    assert chascomus["latitude"] == pytest.approx(-35.618688)
    assert chascomus["longitude"] == pytest.approx(-57.903981)


def test_integrate_rejects_unmatched_ids(
    sample_agricultural_data,
    sample_geographic_data,
):
    """Verify that unmatched identifiers raise an error."""

    agricultural = sample_agricultural_data.copy()

    agricultural.loc[0, "departamento_id"] = "06999"

    geographic = clean_geographic_data(
        pd.json_normalize(
            sample_geographic_data["departamentos"]
        )
    )

    with pytest.raises(
        ValueError,
        match="Unmatched geographic identifiers",
    ):
        integrate_agricultural_geography(
            agricultural,
            geographic,
        )
