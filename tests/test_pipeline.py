"""Integration tests for agricultural and geographic data pipelines."""

import json

import pandas as pd
import pytest

from agro_data import pipeline

from agro_data.pipeline import (
    run_agricultural_pipeline,
    run_geographic_pipeline,
)

from agro_data.pipeline import (
    run_calendar_pipeline,
    run_regional_pipeline,
)

def test_run_agricultural_pipeline(tmp_path):
    """Verify the complete agricultural processing workflow."""

    raw_path = tmp_path / "agricultural_sample.csv"

    raw_path.write_text(
        "cultivo,anio,campania,provincia,provincia_id,"
        "departamento,departamento_id,"
        "superficie_sembrada_ha,superficie_cosechada_ha,"
        "produccion_tm,rendimiento_kgxha\n"
        "soja 1ra,2010,2010/2011,Buenos Aires,06,"
        "Pergamino,06623,100,90,270,3000\n"
        "soja 1ra,2011,2011/2012,Buenos Aires,06,"
        "Pergamino,06623,120,110,330,3000\n"
        "maiz,2010,2010/2011,Buenos Aires,06,"
        "Pergamino,06623,100,100,800,8000\n"
        "soja 1ra,2010,2010/2011,Cordoba,14,"
        "Marcos Juarez,14084,100,100,300,3000\n"
        "soja 1ra,2020,2020/2021,Buenos Aires,06,"
        "Pergamino,06623,100,100,300,3000\n",
        encoding="utf-8",
    )

    cleaned_data, checks = run_agricultural_pipeline(
        raw_path=raw_path,
        province_id="06",
        crop="soja 1ra",
        start_year=2010,
        end_year=2019,
    )

    assert len(cleaned_data) == 2

    assert cleaned_data["provincia_id"].eq("06").all()
    assert cleaned_data["cultivo"].eq("soja 1ra").all()
    assert cleaned_data["departamento_id"].eq("06623").all()

    assert checks["total_observations"] == 2
    assert checks["unique_departments"] == 1
    assert checks["missing_keys"] == 0
    assert checks["duplicate_keys"] == 0
    assert checks["invalid_department_ids"] == 0
    assert checks["missing_numeric_values"] == 0
    assert checks["negative_numeric_values"] == 0
    assert checks["harvested_exceeds_planted"] == 0


def test_run_geographic_pipeline(tmp_path):
    """Verify the complete geographic integration workflow."""

    agricultural_data = pd.DataFrame(
        {
            "departamento_id": ["06007", "06217", "06007"],
            "departamento": [
                "Adolfo Alsina",
                "Chascomús",
                "Adolfo Alsina",
            ],
            "provincia_id": ["06"] * 3,
            "provincia": ["Buenos Aires"] * 3,
            "campania": [
                "2010/2011",
                "2010/2011",
                "2011/2012",
            ],
            "cultivo": ["soja 1ra"] * 3,
        }
    )

    geographic_data = {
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

    geographic_path = tmp_path / "geographic_sample.json"

    geographic_path.write_text(
        json.dumps(geographic_data),
        encoding="utf-8",
    )

    integrated_data, checks = run_geographic_pipeline(
        agricultural_data=agricultural_data,
        geographic_path=geographic_path,
    )

    assert len(integrated_data) == 3

    assert integrated_data["georef_department_id"].nunique() == 2

    assert integrated_data["latitude"].notna().all()
    assert integrated_data["longitude"].notna().all()

    assert integrated_data["geographic_id_harmonized"].sum() == 1

    chascomus = integrated_data.loc[
        integrated_data["departamento_id"] == "06217"
    ].iloc[0]

    assert chascomus["georef_department_id"] == "06218"
    assert chascomus["latitude"] == pytest.approx(-35.618688)
    assert chascomus["longitude"] == pytest.approx(-57.903981)

    assert checks["total_records"] == 2
    assert checks["unique_department_ids"] == 2
    assert checks["duplicate_department_ids"] == 0
    assert checks["missing_values"] == 0
    assert checks["invalid_department_ids"] == 0
    assert checks["invalid_latitudes"] == 0
    assert checks["invalid_longitudes"] == 0

    assert "georef_department_id" not in agricultural_data.columns


@pytest.fixture
def rainfall_pipeline_arguments(tmp_path):
    """Provide reusable arguments for rainfall pipeline tests."""

    return {
        "agricultural_data": pd.DataFrame({
            "georef_department_id": ["06007"]
        }),
        "start_date": "2020-01-01",
        "end_date": "2020-01-03",
        "endpoint": "https://example.com",
        "destination_dir": tmp_path,
        "parameters": "PRECTOTCORR",
        "community": "AG",
        "time_standard": "LST",
    }


def test_run_rainfall_pipeline(
    monkeypatch,
    rainfall_pipeline_arguments,
):
    """Verify successful rainfall pipeline execution."""

    expected_data = pd.DataFrame({
        "georef_department_id": ["06007"],
        "date": [pd.Timestamp("2020-01-01")],
        "rainfall_mm": [5.0],
    })

    download_report = {"passed": True}
    quality_report = {"passed": True}

    monkeypatch.setattr(
        pipeline,
        "download_rainfall_batch",
        lambda **kwargs: download_report,
    )

    monkeypatch.setattr(
        pipeline,
        "process_rainfall_batch",
        lambda **kwargs: (
            expected_data,
            quality_report,
        ),
    )

    data, report = pipeline.run_rainfall_pipeline(
        **rainfall_pipeline_arguments
    )

    pd.testing.assert_frame_equal(data, expected_data)

    assert report["passed"] is True
    assert report["download_report"] == download_report


def test_rainfall_pipeline_stops_after_failed_download(
    monkeypatch,
    rainfall_pipeline_arguments,
):
    """Prevent processing after failed rainfall acquisition."""

    monkeypatch.setattr(
        pipeline,
        "download_rainfall_batch",
        lambda **kwargs: {"passed": False},
    )

    def unexpected_processing(**kwargs):
        pytest.fail(
            "Processing should not run after failed acquisition."
        )

    monkeypatch.setattr(
        pipeline,
        "process_rainfall_batch",
        unexpected_processing,
    )

    with pytest.raises(RuntimeError):
        pipeline.run_rainfall_pipeline(
            **rainfall_pipeline_arguments
        )


def test_rainfall_pipeline_preserves_failed_validation(
    monkeypatch,
    rainfall_pipeline_arguments,
):
    """Preserve failed rainfall quality-control results."""

    monkeypatch.setattr(
        pipeline,
        "download_rainfall_batch",
        lambda **kwargs: {"passed": True},
    )

    monkeypatch.setattr(
        pipeline,
        "process_rainfall_batch",
        lambda **kwargs: (
            pd.DataFrame(),
            {"passed": False},
        ),
    )

    data, report = pipeline.run_rainfall_pipeline(
        **rainfall_pipeline_arguments
    )

    assert data.empty
    assert report["passed"] is False
    assert report["download_report"]["passed"] is True


def test_calendar_pipeline_study_period():
    calendars, report = run_calendar_pipeline(
        reference_path="data/reference/soybean_reference_calendars.csv",
        start_year=2010,
        end_year=2019,
    )

    assert len(calendars) == 50
    assert report["passed"] is True
    assert report["total_records"] == 50
    assert report["unique_campaigns"] == 10
    assert report["unique_ora_zones"] == 5
    assert report["duplicate_keys"] == 0
    assert report["missing_values"] == 0


def test_calendar_pipeline_historical_period():
    calendars, report = run_calendar_pipeline(
        reference_path="data/reference/soybean_reference_calendars.csv",
        start_year=1981,
        end_year=2008,
    )

    assert len(calendars) == 140
    assert report["passed"] is True
    assert report["total_records"] == 140
    assert report["unique_campaigns"] == 28
    assert report["unique_ora_zones"] == 5
    assert report["duplicate_keys"] == 0
    assert report["missing_values"] == 0


@pytest.fixture
def regional_pipeline_inputs(tmp_path):
    """Provide agricultural data and regional mapping inputs."""

    agricultural_data = pd.DataFrame({
        "georef_department_id": [
            "06007",
            "06007",
            "06028",
        ],
        "campania": [
            "2010/2011",
            "2011/2012",
            "2010/2011",
        ],
    })

    mapping_path = tmp_path / "municipality_ora_mapping.csv"

    mapping_path.write_text(
        "municipio_id,municipio_nombre,ora_zone,"
        "assignment_status\n"
        "060007,Adolfo Alsina,Buenos Aires Oeste,"
        "working_assignment\n"
        "060028,Almirante Brown,,unassigned\n",
        encoding="utf-8",
    )

    return agricultural_data, mapping_path


def test_run_regional_pipeline(regional_pipeline_inputs):
    """Verify successful regional integration and quality reporting."""

    agricultural_data, mapping_path = regional_pipeline_inputs

    integrated_data, report = run_regional_pipeline(
        agricultural_data=agricultural_data,
        mapping_path=mapping_path,
    )

    assert len(integrated_data) == len(agricultural_data)

    assert report["passed"] is True
    assert report["mapping_report"]["passed"] is True

    assert report["input_observations"] == 3
    assert report["output_observations"] == 3

    assert report["unique_municipalities"] == 2
    assert report["assigned_municipalities"] == 1
    assert report["unassigned_municipalities"] == 1

    assert report["assigned_observations"] == 2
    assert report["unassigned_observations"] == 1

    assert report["unique_ora_zones"] == 1

    assigned = integrated_data.loc[
        integrated_data["georef_department_id"] == "06007"
    ]

    assert assigned["ora_zone"].eq("TLAU").all()

    assert assigned["region_name"].eq(
        "Buenos Aires Oeste"
    ).all()

    unassigned = integrated_data.loc[
        integrated_data["georef_department_id"] == "06028"
    ]

    assert unassigned["ora_zone"].isna().all()

    assert "ora_zone" not in agricultural_data.columns


def test_regional_pipeline_rejects_invalid_mapping(
    regional_pipeline_inputs,
):
    """Prevent integration when regional mapping validation fails."""

    agricultural_data, mapping_path = regional_pipeline_inputs

    mapping_path.write_text(
        "municipio_id,municipio_nombre,ora_zone,"
        "assignment_status\n"
        "060007,Adolfo Alsina,Unknown Region,"
        "working_assignment\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        run_regional_pipeline(
            agricultural_data=agricultural_data,
            mapping_path=mapping_path,
        )


def test_regional_pipeline_rejects_unmatched_identifiers(
    regional_pipeline_inputs,
):
    """Reject agricultural locations absent from the mapping."""

    agricultural_data, mapping_path = regional_pipeline_inputs

    agricultural_data = agricultural_data.copy()

    agricultural_data.loc[
        0, "georef_department_id"
    ] = "06882"

    with pytest.raises(ValueError):
        run_regional_pipeline(
            agricultural_data=agricultural_data,
            mapping_path=mapping_path,
        )


