"""Tests for dataset and quality-control report exports."""

import json

import pandas as pd
import pytest

from agro_data.export import (
    export_agricultural_data,
    export_geographic_data,
    export_rainfall_data,
    export_calendar_data,
    export_regional_data,
)


def test_export_agricultural_data(tmp_path):
    """Verify agricultural dataset and quality report exports."""

    cleaned_data = pd.DataFrame({
        "departamento_id": ["06623", "06623"],
        "campania": ["2010/2011", "2011/2012"],
        "produccion_tm": [15000, 18000],
    })

    quality_checks = {
        "total_observations": 2,
        "duplicate_keys": 0,
        "missing_keys": 0,
    }

    output_dir = tmp_path / "interim"

    data_path, report_path = export_agricultural_data(
        cleaned_data,
        quality_checks,
        output_dir,
    )

    assert data_path.exists()
    assert report_path.exists()

    assert data_path.name == "agricultural_clean.csv"
    assert report_path.name == "agricultural_quality_report.json"

    exported_data = pd.read_csv(
        data_path,
        dtype={"departamento_id": str},
    )

    pd.testing.assert_frame_equal(
        exported_data,
        cleaned_data,
    )

    with report_path.open("r", encoding="utf-8") as file:
        exported_report = json.load(file)

    assert exported_report == quality_checks


def test_export_geographic_data(tmp_path):
    """Verify integrated geographic exports and file isolation."""

    agricultural_data = pd.DataFrame({
        "departamento_id": ["06007", "06217"],
        "campania": ["2010/2011", "2010/2011"],
        "produccion_tm": [15000, 18000],
    })

    integrated_data = agricultural_data.assign(
        georef_department_id=["06007", "06218"],
        latitude=[-37.196762, -35.618688],
        longitude=[-63.056055, -57.903981],
        geographic_id_harmonized=[False, True],
    )

    agricultural_checks = {
        "total_observations": 2,
        "duplicate_keys": 0,
        "missing_keys": 0,
    }

    geographic_checks = {
        "total_records": 2,
        "unique_department_ids": 2,
        "duplicate_department_ids": 0,
        "missing_values": 0,
        "invalid_latitudes": 0,
        "invalid_longitudes": 0,
    }

    output_dir = tmp_path / "interim"

    agricultural_path, agricultural_report_path = (
        export_agricultural_data(
            agricultural_data,
            agricultural_checks,
            output_dir,
        )
    )

    original_data = agricultural_path.read_bytes()
    original_report = agricultural_report_path.read_bytes()

    data_path, report_path = export_geographic_data(
        integrated_data,
        geographic_checks,
        output_dir,
    )

    assert data_path.exists()
    assert report_path.exists()

    assert data_path.name == "agricultural_geographic.csv"
    assert report_path.name == "geographic_quality_report.json"

    exported_data = pd.read_csv(
        data_path,
        dtype={
            "departamento_id": str,
            "georef_department_id": str,
        },
    )

    pd.testing.assert_frame_equal(
        exported_data,
        integrated_data,
    )

    with report_path.open("r", encoding="utf-8") as file:
        exported_report = json.load(file)

    assert exported_report == geographic_checks

    assert agricultural_path.read_bytes() == original_data
    assert agricultural_report_path.read_bytes() == original_report


@pytest.fixture
def sample_rainfall_export_data():
    return pd.DataFrame({
        "georef_department_id": ["06007", "06007", "06218"],
        "date": pd.to_datetime([
            "2020-01-01",
            "2020-01-02",
            "2020-01-01",
        ]),
        "rainfall_mm": [2.5, 0.0, 8.2],
    })


def test_export_rainfall_data(
    sample_rainfall_export_data,
    tmp_path,
):
    quality_report = {
        "total_observations": 3,
        "passed": True,
    }

    data_path, report_path = export_rainfall_data(
        rainfall_data=sample_rainfall_export_data,
        quality_report=quality_report,
        output_dir=tmp_path,
    )

    assert data_path.exists()
    assert report_path.exists()

    assert data_path.name == "rainfall_clean.csv"
    assert report_path.name == "rainfall_quality_report.json"

    exported_data = pd.read_csv(
        data_path,
        dtype={"georef_department_id": str},
        parse_dates=["date"],
    )

    pd.testing.assert_frame_equal(
        exported_data,
        sample_rainfall_export_data,
    )

    exported_report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    assert exported_report == quality_report


def test_export_rejects_failed_rainfall_validation(
    sample_rainfall_export_data,
    tmp_path,
):
    quality_report = {"passed": False}

    with pytest.raises(ValueError):
        export_rainfall_data(
            rainfall_data=sample_rainfall_export_data,
            quality_report=quality_report,
            output_dir=tmp_path,
        )

    assert not list(tmp_path.iterdir())


def test_export_rejects_empty_rainfall_data(
    sample_rainfall_export_data,
    tmp_path,
):
    empty_data = sample_rainfall_export_data.iloc[0:0]

    with pytest.raises(ValueError):
        export_rainfall_data(
            rainfall_data=empty_data,
            quality_report={"passed": True},
            output_dir=tmp_path,
        )

    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "calendar_type",
    ["historical", "study"],
)
def test_export_calendar_data(tmp_path, calendar_type):
    calendar_data = pd.DataFrame({
        "campania": ["2010/11"],
        "ora_zone": ["PERG"],
        "crop_start": ["2010-10-20"],
        "crop_end": ["2011-03-23"],
    })

    quality_report = {
        "passed": True,
        "total_records": 1,
    }

    data_path, report_path = export_calendar_data(
        calendar_data,
        quality_report,
        tmp_path,
        calendar_type,
    )

    assert data_path.exists()
    assert report_path.exists()

    assert data_path.name == (
        f"{calendar_type}_calendars.csv"
    )

    assert report_path.name == (
        f"{calendar_type}_calendar_quality_report.json"
    )

    exported_data = pd.read_csv(data_path)

    pd.testing.assert_frame_equal(
        exported_data,
        calendar_data,
    )

    with report_path.open("r", encoding="utf-8") as file:
        exported_report = json.load(file)

    assert exported_report == quality_report


def test_export_calendar_invalid_type(tmp_path):
    calendar_data = pd.DataFrame({
        "ora_zone": ["PERG"],
    })

    with pytest.raises(ValueError, match="Calendar type"):
        export_calendar_data(
            calendar_data,
            {"passed": True},
            tmp_path,
            "invalid",
        )


def test_export_calendar_failed_validation(tmp_path):
    calendar_data = pd.DataFrame({
        "ora_zone": ["PERG"],
    })

    with pytest.raises(ValueError, match="failed validation"):
        export_calendar_data(
            calendar_data,
            {"passed": False},
            tmp_path,
            "study",
        )


def test_export_calendar_empty_dataset(tmp_path):
    calendar_data = pd.DataFrame()

    with pytest.raises(ValueError, match="empty"):
        export_calendar_data(
            calendar_data,
            {"passed": True},
            tmp_path,
            "study",
        )


@pytest.fixture
def sample_regional_export_data():
    """Provide sample regionally integrated agricultural data."""

    return pd.DataFrame({
        "georef_department_id": ["06007", "06623", "06028"],
        "municipio_id": ["060007", "060623", "060028"],
        "municipio_nombre": [
            "Adolfo Alsina",
            "Pergamino",
            "Almirante Brown",
        ],
        "campania": ["2010/2011"] * 3,
        "ora_zone": ["TLAU", "PERG", None],
        "region_name": [
            "Buenos Aires Oeste",
            "Buenos Aires Norte",
            None,
        ],
        "assignment_status": [
            "working_assignment",
            "working_assignment",
            "unassigned",
        ],
    })


def test_export_regional_data(
    sample_regional_export_data,
    tmp_path,
):
    """Verify regional dataset and quality report exports."""

    quality_report = {
        "passed": True,
        "output_observations": 3,
        "assigned_municipalities": 2,
        "unassigned_municipalities": 1,
    }

    output_dir = tmp_path / "interim"

    data_path, report_path = export_regional_data(
        integrated_data=sample_regional_export_data,
        quality_report=quality_report,
        output_dir=output_dir,
    )

    assert data_path.exists()
    assert report_path.exists()

    assert data_path.name == "agricultural_regional.csv"
    assert report_path.name == "regional_quality_report.json"

    exported_data = pd.read_csv(
        data_path,
        dtype={
            "georef_department_id": str,
            "municipio_id": str,
        },
    )

    expected_data = sample_regional_export_data.copy()

    for column in ["ora_zone", "region_name"]:
        expected_data[column] = expected_data[column].fillna("")
        exported_data[column] = exported_data[column].fillna("")

    pd.testing.assert_frame_equal(
        exported_data,
        expected_data,
    )

    exported_report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    assert exported_report == quality_report

    assert exported_data["assignment_status"].eq(
        "unassigned"
    ).sum() == 1


def test_export_rejects_failed_regional_validation(
    sample_regional_export_data,
    tmp_path,
):
    """Prevent exports when regional validation fails."""

    with pytest.raises(ValueError, match="failed validation"):
        export_regional_data(
            integrated_data=sample_regional_export_data,
            quality_report={"passed": False},
            output_dir=tmp_path,
        )

    assert not list(tmp_path.iterdir())


def test_export_rejects_empty_regional_data(
    sample_regional_export_data,
    tmp_path,
):
    """Prevent exports of empty regional datasets."""

    empty_data = sample_regional_export_data.iloc[0:0]

    with pytest.raises(ValueError, match="empty"):
        export_regional_data(
            integrated_data=empty_data,
            quality_report={"passed": True},
            output_dir=tmp_path,
        )

    assert not list(tmp_path.iterdir())


