"""Tests for the agricultural command-line interface."""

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

    