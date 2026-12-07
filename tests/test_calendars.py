"""Tests for soybean reference and campaign calendars."""

from pathlib import Path

import pandas as pd
import pytest

from agro_data.calendars import (
    load_reference_calendars,
    validate_reference_calendars,
    generate_campaign_calendars,
    calculate_period_durations,
    validate_campaign_calendars,
)


REFERENCE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "reference"
    / "soybean_reference_calendars.csv"
)


@pytest.fixture
def reference_calendars():
    return load_reference_calendars(REFERENCE_PATH)


@pytest.fixture
def campaign_calendars(reference_calendars):
    calendars = generate_campaign_calendars(
        reference_calendars, 2010, 2019
    )

    return calculate_period_durations(calendars)


def test_load_reference_calendars(reference_calendars):
    assert len(reference_calendars) == 5
    assert reference_calendars["ora_zone"].nunique() == 5


def test_missing_reference_column(reference_calendars):
    invalid = reference_calendars.drop(columns=["D_start"])

    with pytest.raises(ValueError):
        validate_reference_calendars(invalid)


def test_missing_reference_value(reference_calendars):
    invalid = reference_calendars.copy()
    invalid.loc[0, "D_start"] = None

    with pytest.raises(ValueError):
        validate_reference_calendars(invalid)


def test_duplicate_reference_zone(reference_calendars):
    invalid = pd.concat(
        [reference_calendars, reference_calendars.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError):
        validate_reference_calendars(invalid)


def test_reference_period_overlap(reference_calendars):
    invalid = reference_calendars.copy()
    mask = invalid["ora_zone"] == "PERG"

    invalid.loc[mask, "E_start"] = "03-13"

    with pytest.raises(ValueError):
        validate_reference_calendars(invalid)


def test_generate_study_calendars(campaign_calendars):
    assert len(campaign_calendars) == 50
    assert campaign_calendars["campania"].nunique() == 10
    assert campaign_calendars["ora_zone"].nunique() == 5


def test_generate_historical_calendars(reference_calendars):
    calendars = generate_campaign_calendars(
        reference_calendars, 1981, 2008
    )

    calendars = calculate_period_durations(calendars)

    validate_campaign_calendars(calendars, 1981, 2008)

    assert len(calendars) == 140
    assert calendars["campania"].nunique() == 28


def test_invalid_year_range(reference_calendars):
    with pytest.raises(ValueError):
        generate_campaign_calendars(
            reference_calendars, 2019, 2010
        )


def test_cross_year_dates(campaign_calendars):
    row = campaign_calendars.loc[
        (campaign_calendars["campania"] == "2010/11")
        & (campaign_calendars["ora_zone"] == "PERG")
    ].iloc[0]

    assert row["crop_start"] == pd.Timestamp("2010-10-20")
    assert row["crop_end"] == pd.Timestamp("2011-03-23")


def test_leap_year_durations(campaign_calendars):
    perg = campaign_calendars.loc[
        campaign_calendars["ora_zone"] == "PERG"
    ].set_index("campania")

    assert perg.loc["2010/11", "D_duration_days"] == 37
    assert perg.loc["2011/12", "D_duration_days"] == 38

    assert perg.loc["2010/11", "C_duration_days"] == 155
    assert perg.loc["2011/12", "C_duration_days"] == 156


def test_period_partition(campaign_calendars):
    assert (
        campaign_calendars["C_duration_days"]
        == campaign_calendars["N_duration_days"]
        + campaign_calendars["D_duration_days"]
        + campaign_calendars["E_duration_days"]
    ).all()


def test_valid_campaign_calendars(campaign_calendars):
    validate_campaign_calendars(
        campaign_calendars, 2010, 2019
    )


def test_duplicate_campaign_record(campaign_calendars):
    invalid = pd.concat(
        [campaign_calendars, campaign_calendars.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError):
        validate_campaign_calendars(invalid, 2010, 2019)


def test_missing_campaign_record(campaign_calendars):
    invalid = campaign_calendars.iloc[1:].copy()

    with pytest.raises(ValueError):
        validate_campaign_calendars(invalid, 2010, 2019)


def test_invalid_campaign_overlap(campaign_calendars):
    invalid = campaign_calendars.copy()
    invalid.loc[0, "E_start"] = invalid.loc[0, "D_end"]

    with pytest.raises(ValueError):
        validate_campaign_calendars(invalid, 2010, 2019)


def test_incorrect_duration(campaign_calendars):
    invalid = campaign_calendars.copy()
    invalid.loc[0, "D_duration_days"] += 1

    with pytest.raises(ValueError):
        validate_campaign_calendars(invalid, 2010, 2019)


from agro_data.calendars import build_municipality_calendar


@pytest.fixture
def sample_agricultural_data():
    return pd.DataFrame({
        "georef_department_id": [
            "06007",
            "06007",
            "06623",
            "06014",
        ],
        "ora_zone": [
            "TLAU",
            "TLAU",
            "PERG",
            None,
        ],
    })


@pytest.fixture
def sample_calendars():
    return pd.DataFrame({
        "campania": ["2010/11", "2010/11"],
        "ora_zone": ["TLAU", "PERG"],
        "crop_start": ["2010-11-15", "2010-10-20"],
        "crop_end": ["2011-04-11", "2011-03-23"],
        "D_start": ["2011-02-03", "2011-02-05"],
        "D_end": ["2011-03-21", "2011-03-13"],
        "E_start": ["2011-03-31", "2011-03-14"],
        "E_end": ["2011-04-11", "2011-03-23"],
    })


def test_build_municipality_calendar(
    sample_agricultural_data,
    sample_calendars,
):
    result = build_municipality_calendar(
        sample_agricultural_data,
        sample_calendars,
    )

    assert len(result) == 2

    assert set(result["georef_department_id"]) == {
        "06007",
        "06623",
    }

    assert not result.duplicated(
        ["georef_department_id", "campania"]
    ).any()

    assert pd.api.types.is_datetime64_any_dtype(
        result["crop_start"]
    )

    municipality = result.loc[
        result["georef_department_id"] == "06007"
    ].iloc[0]

    assert municipality["ora_zone"] == "TLAU"

    assert municipality["crop_start"] == pd.Timestamp(
        "2010-11-15"
    )


def test_missing_agricultural_columns(
    sample_agricultural_data,
    sample_calendars,
):
    invalid_data = sample_agricultural_data.drop(
        columns=["ora_zone"]
    )

    with pytest.raises(ValueError, match="Missing agricultural"):
        build_municipality_calendar(
            invalid_data,
            sample_calendars,
        )


def test_conflicting_regional_assignments(
    sample_calendars,
):
    agricultural_data = pd.DataFrame({
        "georef_department_id": ["06007", "06007"],
        "ora_zone": ["TLAU", "PERG"],
    })

    with pytest.raises(ValueError, match="conflicting"):
        build_municipality_calendar(
            agricultural_data,
            sample_calendars,
        )


def test_no_valid_regional_assignments(
    sample_calendars,
):
    agricultural_data = pd.DataFrame({
        "georef_department_id": ["06007"],
        "ora_zone": [None],
    })

    with pytest.raises(ValueError, match="No municipalities"):
        build_municipality_calendar(
            agricultural_data,
            sample_calendars,
        )


def test_duplicate_municipality_campaign_calendars(
    sample_agricultural_data,
    sample_calendars,
):
    duplicate_calendars = pd.concat(
        [sample_calendars, sample_calendars],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="Duplicate"):
        build_municipality_calendar(
            sample_agricultural_data,
            duplicate_calendars,
        )


def test_multiple_campaign_calendars(
    sample_agricultural_data,
    sample_calendars,
):
    additional_calendars = sample_calendars.copy()
    additional_calendars["campania"] = "2011/12"

    date_columns = [
        "crop_start",
        "crop_end",
        "D_start",
        "D_end",
        "E_start",
        "E_end",
    ]

    for column in date_columns:
        additional_calendars[column] = (
            pd.to_datetime(additional_calendars[column])
            + pd.DateOffset(years=1)
        ).dt.strftime("%Y-%m-%d")

    calendars = pd.concat(
        [sample_calendars, additional_calendars],
        ignore_index=True,
    )

    result = build_municipality_calendar(
        sample_agricultural_data,
        calendars,
    )

    assert len(result) == 4

    assert result["campania"].nunique() == 2

    assert result["georef_department_id"].nunique() == 2
