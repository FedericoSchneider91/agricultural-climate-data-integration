"""Unit tests for agricultural data cleaning functions."""

import pandas as pd
import pytest

from agro_data.cleaning import (
    load_agricultural_data,
    filter_agricultural_data,
    clean_agricultural_data,
    validate_agricultural_data,
)


@pytest.fixture
def sample_agricultural_data():
    """Create a controlled agricultural dataset for testing."""

    return pd.DataFrame({
        "cultivo": [
            "soja 1ra",
            "soja 1ra",
            "soja 1ra",
            "soja 2da",
            "soja 1ra",
        ],
        "anio": [
            "2010", "2011", "2008", "2010", "2010"
        ],
        "campania": [
            "2010/2011",
            "2011/2012",
            "2008/2009",
            "2010/2011",
            "2010/2011",
        ],
        "provincia": [
            "Buenos Aires",
            "Buenos Aires",
            "Buenos Aires",
            "Buenos Aires",
            "Córdoba",
        ],
        "provincia_id": [
            "06", "06", "06", "06", "14"
        ],
        "departamento": [
            "Balcarce",
            "Balcarce",
            "Balcarce",
            "Balcarce",
            "Marcos Juárez",
        ],
        "departamento_id": [
            "06063",
            "06063",
            "06063",
            "06063",
            "14084",
        ],
        "superficie_sembrada_ha": [
            "1000", "1200", "500", "800", "1500"
        ],
        "superficie_cosechada_ha": [
            "950", "1100", "0", "750", "1400"
        ],
        "produccion_tm": [
            "2850", "3520", "0", "1875", "4900"
        ],
        "rendimiento_kgxha": [
            "3000", "3200", "0", "2500", "3500"
        ],
    })


def test_load_agricultural_data(
    tmp_path,
    sample_agricultural_data,
):
    """Verify that loading preserves original source values."""

    file_path = tmp_path / "agricultural_sample.csv"

    sample_agricultural_data.to_csv(
        file_path,
        index=False,
        encoding="utf-8",
    )

    loaded = load_agricultural_data(file_path)

    assert len(loaded) == 5
    assert len(loaded.columns) == 11

    assert loaded.loc[0, "provincia_id"] == "06"
    assert loaded.loc[0, "departamento_id"] == "06063"
    assert loaded.loc[0, "anio"] == "2010"
    assert loaded.loc[0, "produccion_tm"] == "2850"

    pd.testing.assert_frame_equal(
        loaded,
        sample_agricultural_data,
        check_dtype=False,
    )

def test_filter_agricultural_data(
    sample_agricultural_data,
):
    """Verify geographic, crop and temporal filtering."""

    filtered = filter_agricultural_data(
        sample_agricultural_data,
        province_id="06",
        crop="soja 1ra",
        start_year=2010,
        end_year=2019,
    )

    assert len(filtered) == 2

    assert filtered["provincia_id"].eq("06").all()
    assert filtered["cultivo"].eq("soja 1ra").all()

    assert set(filtered["anio"]) == {
        "2010",
        "2011",
    }

    # Confirm that the original dataset is unchanged.
    assert len(sample_agricultural_data) == 5


def test_filter_preserves_historical_observations(
    sample_agricultural_data,
):
    """Verify that historical zero-harvest records are retained."""

    filtered = filter_agricultural_data(
        sample_agricultural_data,
        province_id="06",
        crop="soja 1ra",
        start_year=2005,
        end_year=2019,
    )

    assert len(filtered) == 3

    historical = filtered.loc[
        filtered["anio"] == "2008"
    ]

    assert len(historical) == 1

    assert historical[
        "superficie_cosechada_ha"
    ].iloc[0] == "0"


def test_filter_invalid_year_range(
    sample_agricultural_data,
):
    """Verify that an invalid campaign range raises an error."""

    with pytest.raises(ValueError):
        filter_agricultural_data(
            sample_agricultural_data,
            province_id="06",
            crop="soja 1ra",
            start_year=2019,
            end_year=2010,
        )


def test_clean_agricultural_data(
    sample_agricultural_data,
):
    """Verify numerical conversion and identifier preservation."""

    original = sample_agricultural_data.copy(deep=True)

    cleaned = clean_agricultural_data(
        sample_agricultural_data
    )

    assert len(cleaned) == len(original)

    numeric_columns = [
        "anio",
        "superficie_sembrada_ha",
        "superficie_cosechada_ha",
        "produccion_tm",
        "rendimiento_kgxha",
    ]

    for column in numeric_columns:
        assert pd.api.types.is_numeric_dtype(
            cleaned[column]
        )

    assert "06" in cleaned["provincia_id"].values
    assert "06063" in cleaned["departamento_id"].values

    assert (
        cleaned["superficie_cosechada_ha"] == 0
    ).any()

    pd.testing.assert_frame_equal(
        sample_agricultural_data,
        original,
    )
def test_clean_text_normalization(
    sample_agricultural_data,
):
    """Verify text normalization and missing-value handling."""

    data = sample_agricultural_data.copy(deep=True)

    data.loc[0, "cultivo"] = "  SOJA 1RA  "
    data.loc[0, "provincia_id"] = " 06 "
    data.loc[0, "departamento_id"] = " 06063 "
    data.loc[0, "departamento"] = "NULL"
    data.loc[0, "provincia"] = ""

    cleaned = clean_agricultural_data(data)

    row = cleaned.loc[
        cleaned["departamento_id"].eq("06063")
        & cleaned["anio"].eq(2010)
    ].iloc[0]

    assert row["cultivo"] == "soja 1ra"
    assert row["provincia_id"] == "06"
    assert row["departamento_id"] == "06063"
    assert pd.isna(row["departamento"])
    assert pd.isna(row["provincia"])

def test_validate_agricultural_data(
    sample_agricultural_data,
):
    """Verify agricultural consistency checks."""

    cleaned = clean_agricultural_data(
        sample_agricultural_data
    )

    checks = validate_agricultural_data(cleaned)

    assert isinstance(checks, dict)

    assert checks["zero_harvested_area"] == 1
    assert checks["zero_production"] == 1
    assert checks["zero_reported_yield"] == 1

    assert checks["harvested_exceeds_planted"] == 0
    assert checks["production_without_harvest"] == 0
    assert checks["harvest_without_production"] == 0

def test_validate_agricultural_inconsistencies(
    sample_agricultural_data,
):
    """Verify detection of inconsistent agricultural observations."""

    cleaned = clean_agricultural_data(
        sample_agricultural_data
    )

    # Harvested area exceeds planted area.
    cleaned.loc[0, "superficie_sembrada_ha"] = 100
    cleaned.loc[0, "superficie_cosechada_ha"] = 150
    cleaned.loc[0, "produccion_tm"] = 300

    # Positive production without harvested area.
    cleaned.loc[1, "superficie_cosechada_ha"] = 0
    cleaned.loc[1, "produccion_tm"] = 100

    # Harvested area without production.
    cleaned.loc[2, "superficie_sembrada_ha"] = 100
    cleaned.loc[2, "superficie_cosechada_ha"] = 100
    cleaned.loc[2, "produccion_tm"] = 0

    checks = validate_agricultural_data(cleaned)

    assert checks["harvested_exceeds_planted"] == 1
    assert checks["production_without_harvest"] == 1
    assert checks["harvest_without_production"] == 1


def test_validate_structural_integrity(
    sample_agricultural_data,
):
    """Verify detection of structural data-quality issues."""

    cleaned = clean_agricultural_data(
        sample_agricultural_data
    )

    # Verify original dataset structure.
    checks = validate_agricultural_data(cleaned)

    assert checks["total_observations"] == len(cleaned)

    assert checks["unique_departments"] == (
        cleaned["departamento_id"].nunique()
    )

    assert checks["missing_keys"] == 0
    assert checks["duplicate_keys"] == 0
    assert checks["invalid_department_ids"] == 0

    # Introduce a duplicate observation.
    data = pd.concat(
        [cleaned, cleaned.iloc[[0]]],
        ignore_index=True,
    )

    # Introduce a missing key.
    data.loc[1, "campania"] = pd.NA

    # Introduce an invalid department identifier.
    data.loc[2, "departamento_id"] = "INVALID"

    checks = validate_agricultural_data(data)

    assert checks["total_observations"] == len(cleaned) + 1
    assert checks["duplicate_keys"] == 2
    assert checks["missing_keys"] == 1
    assert checks["invalid_department_ids"] == 1



def test_validate_numeric_integrity(
    sample_agricultural_data,
):
    """Verify detection of numeric data-quality issues."""

    cleaned = clean_agricultural_data(
        sample_agricultural_data
    )

    checks = validate_agricultural_data(cleaned)

    assert checks["missing_numeric_values"] == 0
    assert checks["negative_numeric_values"] == 0

    # Introduce a missing numeric value.
    cleaned.loc[0, "produccion_tm"] = float("nan")

    # Introduce a negative agricultural value.
    cleaned.loc[1, "rendimiento_kgxha"] = -100

    # Introduce zero planted area.
    cleaned.loc[2, "superficie_sembrada_ha"] = 0

    checks = validate_agricultural_data(cleaned)

    assert checks["missing_numeric_values"] == 1
    assert checks["negative_numeric_values"] == 1

    assert checks["zero_planted_area"] == int(
        (cleaned["superficie_sembrada_ha"] == 0).sum()
    )    