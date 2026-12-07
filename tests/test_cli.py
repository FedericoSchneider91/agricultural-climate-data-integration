"""Tests for the agricultural command-line interface."""
import json

from pathlib import Path

import sys
from unittest.mock import Mock

import pandas as pd
import pytest

from agro_data import cli


def test_cli_help(monkeypatch, capsys):
    """Verify that the CLI displays its help message."""

    monkeypatch.setattr(
        sys, "argv", ["agro-data", "--help"]
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 0
    assert "usage:" in capsys.readouterr().out.lower()


def test_cli_execution(monkeypatch, tmp_path, capsys):
    """Verify CLI orchestration and output generation."""

    cleaned_data = pd.DataFrame({
        "departamento_id": ["06623", "06623"]
    })

    quality_checks = {
        "total_observations": 2,
        "unique_departments": 1,
    }

    mock_pipeline = Mock(
        return_value=(cleaned_data, quality_checks)
    )

    monkeypatch.setattr(
        cli,
        "run_agricultural_pipeline",
        mock_pipeline,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "agro-data",
            "--raw-path",
            "data/raw/test_agricultural.csv",
            "--output-dir",
            str(tmp_path),
            "--province-id",
            "06",
            "--crop",
            "maiz",
            "--start-year",
            "2010",
            "--end-year",
            "2015",
        ],
    )

    cli.main()

    mock_pipeline.assert_called_once_with(
        Path("data/raw/test_agricultural.csv"),
        province_id="06",
        crop="maiz",
        start_year=2010,
        end_year=2015,
    )

    assert (tmp_path / "agricultural_clean.csv").exists()
    assert (
        tmp_path / "agricultural_quality_report.json"
    ).exists()

    output = capsys.readouterr().out

    assert "Agricultural pipeline completed." in output
    assert "Observations: 2" in output
    assert "Departments: 1" in output

def test_cli_invalid_year_range(monkeypatch, capsys):
    """Verify that the CLI rejects invalid year ranges."""

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "agro-data",
            "--start-year",
            "2019",
            "--end-year",
            "2010",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2

    output = capsys.readouterr().err

    assert "Start year cannot exceed end year." in output

def test_cli_geographic_execution(
    monkeypatch,
    tmp_path,
    capsys,
):
    """Verify CLI orchestration of geographic integration."""

    cleaned_data = pd.DataFrame({
        "departamento_id": ["06007", "06217"],
    })

    agricultural_checks = {
        "total_observations": 2,
        "unique_departments": 2,
    }

    integrated_data = cleaned_data.assign(
        georef_department_id=["06007", "06218"],
        latitude=[-37.196762, -35.618688],
        longitude=[-63.056055, -57.903981],
        geographic_id_harmonized=[False, True],
    )

    geographic_checks = {
        "total_records": 2,
        "unique_department_ids": 2,
        "duplicate_department_ids": 0,
        "missing_values": 0,
    }

    mock_agricultural_pipeline = Mock(
        return_value=(
            cleaned_data,
            agricultural_checks,
        )
    )

    mock_geographic_pipeline = Mock(
        return_value=(
            integrated_data,
            geographic_checks,
        )
    )

    monkeypatch.setattr(
        cli,
        "run_agricultural_pipeline",
        mock_agricultural_pipeline,
    )

    monkeypatch.setattr(
        cli,
        "run_geographic_pipeline",
        mock_geographic_pipeline,
    )

    geographic_path = tmp_path / "geographic_sample.json"

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "agro-data",
            "--geographic-path",
            str(geographic_path),
            "--output-dir",
            str(tmp_path),
        ],
    )

    cli.main()

    mock_agricultural_pipeline.assert_called_once()

    mock_geographic_pipeline.assert_called_once_with(
        agricultural_data=cleaned_data,
        geographic_path=geographic_path,
    )

    assert (tmp_path / "agricultural_clean.csv").exists()

    assert (
        tmp_path / "agricultural_quality_report.json"
    ).exists()

    assert (
        tmp_path / "agricultural_geographic.csv"
    ).exists()

    assert (
        tmp_path / "geographic_quality_report.json"
    ).exists()

    output = capsys.readouterr().out

    assert "Agricultural pipeline completed." in output
    assert "Geographic pipeline completed." in output
    assert "Geographic departments: 2" in output
    assert "Harmonized observations: 1" in output


@pytest.fixture
def rainfall_cli_setup(monkeypatch, tmp_path):
    """Prepare simulated data and configuration for rainfall CLI tests."""

    cleaned_data = pd.DataFrame({
        "departamento_id": ["06007", "06218"],
    })

    agricultural_checks = {
        "total_observations": 2,
        "unique_departments": 2,
    }

    integrated_data = cleaned_data.assign(
        georef_department_id=["06007", "06218"],
        latitude=[-37.196762, -35.618688],
        longitude=[-63.056055, -57.903981],
        geographic_id_harmonized=[False, False],
    )

    geographic_checks = {
        "total_records": 2,
        "unique_department_ids": 2,
        "duplicate_department_ids": 0,
        "missing_values": 0,
    }

    rainfall_data = pd.DataFrame({
        "georef_department_id": ["06007", "06218"],
        "date": pd.to_datetime([
            "2020-01-01",
            "2020-01-01",
        ]),
        "rainfall_mm": [5.2, 10.4],
    })

    rainfall_checks = {
        "passed": True,
        "total_observations": 2,
        "download_report": {
            "downloaded_count": 0,
            "skipped_count": 2,
            "failed_count": 0,
            "passed": True,
        },
    }

    monkeypatch.setattr(
        cli,
        "run_agricultural_pipeline",
        Mock(return_value=(
            cleaned_data,
            agricultural_checks,
        )),
    )

    monkeypatch.setattr(
        cli,
        "run_geographic_pipeline",
        Mock(return_value=(
            integrated_data,
            geographic_checks,
        )),
    )

    mock_rainfall_pipeline = Mock(
        return_value=(
            rainfall_data,
            rainfall_checks,
        )
    )

    monkeypatch.setattr(
        cli,
        "run_rainfall_pipeline",
        mock_rainfall_pipeline,
    )

    config = {
        "nasa_power_rainfall": {
            "start_date": "20200101",
            "end_date": "20200101",
            "endpoint": (
                "https://power.larc.nasa.gov/"
                "api/temporal/daily/point"
            ),
            "destination_dir": str(
                tmp_path / "raw_rainfall"
            ),
            "parameters": ["PRECTOTCORR"],
            "community": "AG",
            "time_standard": "LST",
        }
    }

    config_path = tmp_path / "sources.json"

    config_path.write_text(
        json.dumps(config),
        encoding="utf-8",
    )

    geographic_path = tmp_path / "geographic.json"

    arguments = [
        "agro-data",
        "--geographic-path",
        str(geographic_path),
        "--output-dir",
        str(tmp_path),
        "--config-path",
        str(config_path),
        "--rainfall",
    ]

    return {
        "arguments": arguments,
        "config": config["nasa_power_rainfall"],
        "config_path": config_path,
        "integrated_data": integrated_data,
        "rainfall_data": rainfall_data,
        "rainfall_checks": rainfall_checks,
        "mock_pipeline": mock_rainfall_pipeline,
    }


@pytest.mark.parametrize(
    "overwrite",
    [False, True],
)
def test_cli_rainfall_execution(
    monkeypatch,
    tmp_path,
    capsys,
    rainfall_cli_setup,
    overwrite,
):
    """Verify rainfall execution and overwrite behavior."""

    setup = rainfall_cli_setup
    arguments = setup["arguments"].copy()
    config = setup["config"]

    if overwrite:
        arguments.append("--overwrite-rainfall")

    monkeypatch.setattr(
        sys,
        "argv",
        arguments,
    )

    cli.main()

    setup["mock_pipeline"].assert_called_once_with(
        agricultural_data=setup["integrated_data"],
        start_date=config["start_date"],
        end_date=config["end_date"],
        endpoint=config["endpoint"],
        destination_dir=Path(
            config["destination_dir"]
        ),
        parameters=config["parameters"],
        community=config["community"],
        time_standard=config["time_standard"],
        overwrite=overwrite,
    )

    data_path = tmp_path / "rainfall_clean.csv"

    report_path = (
        tmp_path / "rainfall_quality_report.json"
    )

    assert data_path.exists()
    assert report_path.exists()

    exported_data = pd.read_csv(
        data_path,
        dtype={"georef_department_id": str},
    )

    assert len(exported_data) == 2

    assert exported_data[
        "georef_department_id"
    ].tolist() == ["06007", "06218"]

    assert exported_data[
        "rainfall_mm"
    ].tolist() == [5.2, 10.4]

    report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    assert report["passed"] is True

    output = capsys.readouterr().out

    assert "Rainfall pipeline completed." in output
    assert "Geographic locations: 2" in output
    assert "Reused files: 2" in output
    assert "Failed downloads: 0" in output


def test_cli_rainfall_requires_geography(
    monkeypatch,
    capsys,
):
    """Reject rainfall processing without geographic data."""

    monkeypatch.setattr(
        sys,
        "argv",
        ["agro-data", "--rainfall"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2

    assert (
        "--rainfall requires --geographic-path."
        in capsys.readouterr().err
    )


def test_cli_overwrite_requires_rainfall(
    monkeypatch,
    capsys,
):
    """Reject rainfall overwrite without rainfall processing."""

    monkeypatch.setattr(
        sys,
        "argv",
        ["agro-data", "--overwrite-rainfall"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2

    assert (
        "--overwrite-rainfall requires --rainfall."
        in capsys.readouterr().err
    )


@pytest.mark.parametrize(
    "configuration_problem, expected_message",
    [
        ("missing", "Invalid rainfall configuration"),
        ("incomplete", "Missing rainfall configuration keys"),
        ("malformed", "Invalid rainfall configuration"),
    ],
)
def test_cli_invalid_rainfall_configuration(
    monkeypatch,
    capsys,
    rainfall_cli_setup,
    configuration_problem,
    expected_message,
):
    """Reject missing, incomplete or malformed configuration."""

    setup = rainfall_cli_setup
    config_path = setup["config_path"]

    if configuration_problem == "missing":
        config_path.unlink()

    elif configuration_problem == "incomplete":
        config_path.write_text(
            json.dumps({
                "nasa_power_rainfall": {
                    "start_date": "20200101",
                }
            }),
            encoding="utf-8",
        )

    else:
        config_path.write_text(
            "{invalid json",
            encoding="utf-8",
        )

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2

    assert expected_message in capsys.readouterr().err

    setup["mock_pipeline"].assert_not_called()

    cli.run_agricultural_pipeline.assert_not_called()


def test_cli_rejects_failed_rainfall_validation(
    monkeypatch,
    tmp_path,
    capsys,
    rainfall_cli_setup,
):
    """Prevent rainfall export when quality control fails."""

    setup = rainfall_cli_setup

    failed_report = {
        **setup["rainfall_checks"],
        "passed": False,
    }

    setup["mock_pipeline"].return_value = (
        setup["rainfall_data"],
        failed_report,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1

    assert (
        "Rainfall quality control failed."
        in capsys.readouterr().err
    )

    assert not (
        tmp_path / "rainfall_clean.csv"
    ).exists()

    assert not (
        tmp_path / "rainfall_quality_report.json"
    ).exists()


@pytest.fixture
def calendar_cli_setup(monkeypatch, tmp_path):
    """Prepare reference calendars and simulated agricultural data."""

    cleaned_data = pd.DataFrame({
        "departamento_id": ["06623"],
    })

    agricultural_checks = {
        "total_observations": 1,
        "unique_departments": 1,
    }

    mock_agricultural_pipeline = Mock(
        return_value=(
            cleaned_data,
            agricultural_checks,
        )
    )

    monkeypatch.setattr(
        cli,
        "run_agricultural_pipeline",
        mock_agricultural_pipeline,
    )

    reference_path = tmp_path / "reference_calendars.csv"

    reference_path.write_text(
        "ora_zone,crop_start,crop_end,"
        "D_start,D_end,E_start,E_end\n"
        "25MY,11-01,03-31,01-19,03-05,03-21,03-31\n"
        "BALC,11-12,04-10,02-11,03-27,04-01,04-10\n"
        "BBLA,11-12,04-10,02-11,03-27,04-01,04-10\n"
        "PERG,10-20,03-23,02-05,03-13,03-14,03-23\n"
        "TLAU,11-15,04-11,02-03,03-21,03-31,04-11\n",
        encoding="utf-8",
    )

    arguments = [
        "agro-data",
        "--calendars",
        "--calendar-reference-path",
        str(reference_path),
        "--output-dir",
        str(tmp_path),
    ]

    return {
        "arguments": arguments,
        "reference_path": reference_path,
        "mock_agricultural_pipeline": (
            mock_agricultural_pipeline
        ),
    }


def test_cli_calendar_execution(
    monkeypatch,
    tmp_path,
    capsys,
    calendar_cli_setup,
):
    """Verify generation and export of both calendar datasets."""

    setup = calendar_cli_setup

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    cli.main()

    setup[
        "mock_agricultural_pipeline"
    ].assert_called_once()

    expected_periods = {
        "historical": (140, 28),
        "study": (50, 10),
    }

    for calendar_type, expected in expected_periods.items():

        expected_records, expected_campaigns = expected

        data_path = (
            tmp_path / f"{calendar_type}_calendars.csv"
        )

        report_path = (
            tmp_path
            / f"{calendar_type}_calendar_quality_report.json"
        )

        assert data_path.exists()
        assert report_path.exists()

        calendar_data = pd.read_csv(data_path)

        report = json.loads(
            report_path.read_text(encoding="utf-8")
        )

        assert len(calendar_data) == expected_records

        assert (
            calendar_data["campania"].nunique()
            == expected_campaigns
        )

        assert calendar_data["ora_zone"].nunique() == 5

        assert report["passed"] is True
        assert report["total_records"] == expected_records
        assert report["unique_campaigns"] == expected_campaigns
        assert report["unique_ora_zones"] == 5
        assert report["duplicate_keys"] == 0
        assert report["missing_values"] == 0

    assert (tmp_path / "agricultural_clean.csv").exists()

    output = capsys.readouterr().out

    assert "Agricultural pipeline completed." in output
    assert "Historical calendars completed." in output
    assert "Study calendars completed." in output


@pytest.mark.parametrize(
    "extra_arguments, expected_message",
    [
        (
            [
                "--historical-start-year", "2008",
                "--historical-end-year", "1981",
            ],
            "Historical start year cannot exceed end year.",
        ),
        (
            [
                "--study-start-year", "2019",
                "--study-end-year", "2010",
            ],
            "Study start year cannot exceed end year.",
        ),
        (
            [
                "--historical-end-year", "2010",
                "--study-start-year", "2010",
            ],
            "Historical campaigns must precede study campaigns.",
        ),
    ],
)
def test_cli_invalid_calendar_year_ranges(
    monkeypatch,
    capsys,
    calendar_cli_setup,
    extra_arguments,
    expected_message,
):
    """Reject invalid or overlapping campaign ranges."""

    setup = calendar_cli_setup

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"] + extra_arguments,
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2

    assert expected_message in capsys.readouterr().err

    setup[
        "mock_agricultural_pipeline"
    ].assert_not_called()


def test_cli_missing_calendar_reference(
    monkeypatch,
    capsys,
    calendar_cli_setup,
):
    """Reject a missing calendar reference file."""

    setup = calendar_cli_setup

    setup["reference_path"].unlink()

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2

    assert (
        "Calendar reference file does not exist."
        in capsys.readouterr().err
    )

    setup[
        "mock_agricultural_pipeline"
    ].assert_not_called()


@pytest.fixture
def regional_cli_setup(tmp_path, monkeypatch):
    """Prepare reusable inputs for regional CLI tests."""

    from agro_data import cli

    raw_path = tmp_path / "agricultural.csv"
    geographic_path = tmp_path / "geographic.json"
    mapping_path = tmp_path / "municipality_ora_mapping.csv"
    output_dir = tmp_path / "interim"

    raw_path.touch()
    geographic_path.touch()
    mapping_path.touch()

    agricultural_data = pd.DataFrame({
        "departamento_id": ["06623"],
        "campania": ["2010/2011"],
        "cultivo": ["soja 1ra"],
    })

    geographic_data = agricultural_data.assign(
        georef_department_id=["06623"],
        geographic_id_harmonized=[False],
        latitude=[-33.9],
        longitude=[-60.6],
    )

    regional_data = geographic_data.assign(
        municipio_id=["060623"],
        municipio_nombre=["Pergamino"],
        ora_zone=["PERG"],
        region_name=["Buenos Aires Norte"],
        assignment_status=["working_assignment"],
    )

    regional_report = {
        "passed": True,
        "unique_municipalities": 1,
        "assigned_municipalities": 1,
        "unassigned_municipalities": 0,
        "unique_ora_zones": 1,
    }

    monkeypatch.setattr(
        cli,
        "run_agricultural_pipeline",
        Mock(return_value=(
            agricultural_data,
            {"unique_departments": 1},
        )),
    )

    monkeypatch.setattr(
        cli,
        "run_geographic_pipeline",
        Mock(return_value=(
            geographic_data,
            {"passed": True},
        )),
    )

    regional_mock = Mock(
        return_value=(regional_data, regional_report)
    )

    monkeypatch.setattr(
        cli,
        "run_regional_pipeline",
        regional_mock,
    )

    arguments = [
        "agro-data",
        "--raw-path", str(raw_path),
        "--geographic-path", str(geographic_path),
        "--region-mapping-path", str(mapping_path),
        "--output-dir", str(output_dir),
        "--regions",
    ]

    return {
        "cli": cli,
        "arguments": arguments,
        "mapping_path": mapping_path,
        "output_dir": output_dir,
        "geographic_data": geographic_data,
        "regional_data": regional_data,
        "regional_report": regional_report,
        "regional_mock": regional_mock,
    }


def test_cli_regional_execution(
    regional_cli_setup,
    monkeypatch,
    capsys,
):
    """Verify successful regional integration and export."""

    setup = regional_cli_setup

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    setup["cli"].main()

    data_path = (
        setup["output_dir"] / "agricultural_regional.csv"
    )

    report_path = (
        setup["output_dir"] / "regional_quality_report.json"
    )

    assert data_path.exists()
    assert report_path.exists()

    exported_data = pd.read_csv(
        data_path,
        dtype={
            "departamento_id": str,
            "georef_department_id": str,
            "municipio_id": str,
        },
    )

    pd.testing.assert_frame_equal(
        exported_data,
        setup["regional_data"],
    )

    exported_report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    assert exported_report == setup["regional_report"]

    setup["regional_mock"].assert_called_once()

    call_arguments = (
        setup["regional_mock"].call_args.kwargs
    )

    pd.testing.assert_frame_equal(
        call_arguments["agricultural_data"],
        setup["geographic_data"],
    )

    assert (
        call_arguments["mapping_path"]
        == setup["mapping_path"]
    )

    captured = capsys.readouterr()

    assert "Regional pipeline completed." in captured.out


def test_cli_regions_requires_geography(
    monkeypatch,
    capsys,
):
    """Reject regional execution without geographic data."""

    from agro_data import cli

    monkeypatch.setattr(
        sys,
        "argv",
        ["agro-data", "--regions"],
    )

    with pytest.raises(SystemExit) as error:
        cli.main()

    assert error.value.code == 2

    captured = capsys.readouterr()

    assert (
        "--regions requires --geographic-path."
        in captured.err
    )


def test_cli_missing_region_mapping(
    regional_cli_setup,
    monkeypatch,
    capsys,
):
    """Reject a missing regional mapping reference file."""

    setup = regional_cli_setup

    setup["mapping_path"].unlink()

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    with pytest.raises(SystemExit) as error:
        setup["cli"].main()

    assert error.value.code == 2

    captured = capsys.readouterr()

    assert (
        "Region mapping file does not exist."
        in captured.err
    )

    setup["regional_mock"].assert_not_called()

    assert not setup["output_dir"].exists()


def test_cli_rejects_failed_regional_validation(
    regional_cli_setup,
    monkeypatch,
    capsys,
):
    """Prevent regional exports after failed quality control."""

    setup = regional_cli_setup

    setup["regional_mock"].return_value = (
        setup["regional_data"],
        {"passed": False},
    )

    export_mock = Mock()

    monkeypatch.setattr(
        setup["cli"],
        "export_regional_data",
        export_mock,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    with pytest.raises(SystemExit) as error:
        setup["cli"].main()

    assert error.value.code == 1

    captured = capsys.readouterr()

    assert (
        "Regional quality control failed."
        in captured.err
    )

    export_mock.assert_not_called()

    assert not (
        setup["output_dir"] / "agricultural_regional.csv"
    ).exists()

    assert not (
        setup["output_dir"] / "regional_quality_report.json"
    ).exists()


@pytest.mark.parametrize(
    "arguments, expected_message",
    [
        (
            ["--database"],
            "--database requires --geographic-path.",
        ),
        (
            [
                "--database",
                "--geographic-path", "geographic.json",
            ],
            "--database requires --regions.",
        ),
        (
            [
                "--database",
                "--geographic-path", "geographic.json",
                "--regions",
            ],
            "--database requires --rainfall.",
        ),
        (
            [
                "--database",
                "--geographic-path", "geographic.json",
                "--regions",
                "--rainfall",
            ],
            "--database requires --calendars.",
        ),
        (
            ["--overwrite-database"],
            "--overwrite-database requires --database.",
        ),
    ],
)
def test_cli_invalid_database_arguments(
    monkeypatch,
    tmp_path,
    capsys,
    arguments,
    expected_message,
):
    """Reject invalid database argument combinations."""

    mapping_path = tmp_path / "region_mapping.csv"
    mapping_path.touch()

    pipeline_mock = Mock()
    database_mock = Mock()

    monkeypatch.setattr(
        cli,
        "run_agricultural_pipeline",
        pipeline_mock,
    )

    monkeypatch.setattr(
        cli,
        "build_database",
        database_mock,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "agro-data",
            "--region-mapping-path",
            str(mapping_path),
            *arguments,
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2
    assert expected_message in capsys.readouterr().err

    pipeline_mock.assert_not_called()
    database_mock.assert_not_called()


def test_cli_database_requires_overwrite_permission(
    monkeypatch,
    tmp_path,
    capsys,
):
    """Protect an existing database from accidental replacement."""

    database_path = tmp_path / "existing.db"
    database_path.write_bytes(b"existing database")

    mapping_path = tmp_path / "region_mapping.csv"
    mapping_path.touch()

    pipeline_mock = Mock()
    database_mock = Mock()

    monkeypatch.setattr(
        cli,
        "run_agricultural_pipeline",
        pipeline_mock,
    )

    monkeypatch.setattr(
        cli,
        "build_database",
        database_mock,
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "agro-data",
            "--database",
            "--database-path", str(database_path),
            "--geographic-path", "geographic.json",
            "--region-mapping-path", str(mapping_path),
            "--regions",
            "--rainfall",
            "--calendars",
        ],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 2

    assert (
        "Database already exists."
        in capsys.readouterr().err
    )

    pipeline_mock.assert_not_called()
    database_mock.assert_not_called()

    assert database_path.read_bytes() == b"existing database"


@pytest.fixture
def database_cli_setup(
    regional_cli_setup,
    tmp_path,
    monkeypatch,
):
    """Prepare consistent inputs for database CLI tests."""

    setup = regional_cli_setup

    rainfall_data = pd.DataFrame({
        "georef_department_id": ["06623"],
        "date": pd.to_datetime(["2020-01-01"]),
        "rainfall_mm": [5.2],
    })

    rainfall_checks = {
        "passed": True,
        "total_observations": 1,
        "download_report": {
            "downloaded_count": 0,
            "skipped_count": 1,
            "failed_count": 0,
            "passed": True,
        },
    }

    monkeypatch.setattr(
        cli,
        "run_rainfall_pipeline",
        Mock(return_value=(
            rainfall_data,
            rainfall_checks,
        )),
    )

    config_path = tmp_path / "sources.json"

    config = {
        "nasa_power_rainfall": {
            "start_date": "20200101",
            "end_date": "20200101",
            "endpoint": (
                "https://power.larc.nasa.gov/"
                "api/temporal/daily/point"
            ),
            "destination_dir": str(
                tmp_path / "raw_rainfall"
            ),
            "parameters": ["PRECTOTCORR"],
            "community": "AG",
            "time_standard": "LST",
        }
    }

    config_path.write_text(
        json.dumps(config),
        encoding="utf-8",
    )

    reference_path = tmp_path / "reference_calendars.csv"

    reference_path.write_text(
        "ora_zone,crop_start,crop_end,"
        "D_start,D_end,E_start,E_end\n"
        "25MY,11-01,03-31,01-19,03-05,03-21,03-31\n"
        "BALC,11-12,04-10,02-11,03-27,04-01,04-10\n"
        "BBLA,11-12,04-10,02-11,03-27,04-01,04-10\n"
        "PERG,10-20,03-23,02-05,03-13,03-14,03-23\n"
        "TLAU,11-15,04-11,02-03,03-21,03-31,04-11\n",
        encoding="utf-8",
    )

    database_path = tmp_path / "agricultural_climate.db"

    table_counts = {
        "ora_regions": 5,
        "municipalities": 1,
        "agricultural_data": 1,
        "daily_rainfall": 1,
        "historical_calendars": 140,
        "study_calendars": 50,
    }

    database_mock = Mock(return_value=table_counts)

    monkeypatch.setattr(
        cli,
        "build_database",
        database_mock,
    )

    arguments = setup["arguments"] + [
        "--rainfall",
        "--config-path", str(config_path),
        "--calendars",
        "--calendar-reference-path", str(reference_path),
        "--database",
        "--database-path", str(database_path),
    ]

    return {
        **setup,
        "arguments": arguments,
        "database_path": database_path,
        "geographic_path": tmp_path / "geographic.json",
        "database_mock": database_mock,
        "table_counts": table_counts,
    }


@pytest.mark.parametrize("overwrite", [False, True])
def test_cli_database_execution(
    monkeypatch,
    capsys,
    database_cli_setup,
    overwrite,
):
    """Verify database generation and overwrite authorization."""

    setup = database_cli_setup
    arguments = list(setup["arguments"])

    if overwrite:
        setup["database_path"].write_bytes(
            b"existing database"
        )
        arguments.append("--overwrite-database")

    monkeypatch.setattr(sys, "argv", arguments)

    cli.main()

    def get_argument(name):
        return Path(arguments[arguments.index(name) + 1])

    setup["database_mock"].assert_called_once_with(
        database_path=setup["database_path"],
        interim_dir=get_argument("--output-dir"),
        geographic_path=get_argument("--geographic-path"),
        region_mapping_path=get_argument("--region-mapping-path"),
        overwrite=overwrite,
    )

    output = capsys.readouterr().out

    assert "Database generation completed." in output
    assert "ora_regions: 5" in output
    assert "Total records: 198" in output
    assert str(setup["database_path"]) in output


def test_cli_database_generation_failure(
    monkeypatch,
    capsys,
    database_cli_setup,
):
    """Return a nonzero exit status when database generation fails."""

    setup = database_cli_setup

    setup["database_mock"].side_effect = ValueError(
        "Simulated database generation failure."
    )

    monkeypatch.setattr(
        sys,
        "argv",
        setup["arguments"],
    )

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == 1

    output = capsys.readouterr()

    assert (
        "Database generation failed: "
        "Simulated database generation failure."
        in output.err
    )

    assert "Database generation completed." not in output.out

    setup["database_mock"].assert_called_once()


