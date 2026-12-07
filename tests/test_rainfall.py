"""Unit tests for NASA POWER rainfall acquisition."""

import json

import pandas as pd

from urllib.parse import urlparse, parse_qs

import pytest

from agro_data.rainfall import build_nasa_power_url

from unittest.mock import Mock

from agro_data import rainfall

ENDPOINT = "https://power.larc.nasa.gov/api/temporal/daily/point"


def test_build_nasa_power_url():
    """Verify NASA POWER API request parameters."""

    url = build_nasa_power_url(
        latitude=-35.618688,
        longitude=-57.903981,
        start_date="1981-01-01",
        end_date="2020-12-31",
        endpoint=ENDPOINT,
    )

    parsed_url = urlparse(url)
    parameters = parse_qs(parsed_url.query)

    assert parsed_url.scheme == "https"
    assert parsed_url.netloc == "power.larc.nasa.gov"
    assert parsed_url.path == "/api/temporal/daily/point"

    assert parameters["latitude"] == ["-35.618688"]
    assert parameters["longitude"] == ["-57.903981"]
    assert parameters["start"] == ["19810101"]
    assert parameters["end"] == ["20201231"]
    assert parameters["parameters"] == ["PRECTOTCORR"]
    assert parameters["community"] == ["AG"]
    assert parameters["format"] == ["JSON"]
    assert parameters["time-standard"] == ["LST"]


@pytest.mark.parametrize("latitude", [-91, 91])
def test_invalid_latitude(latitude):
    """Verify that invalid latitudes are rejected."""

    with pytest.raises(ValueError, match="Latitude"):
        build_nasa_power_url(
            latitude=latitude,
            longitude=-57.903981,
            start_date="1981-01-01",
            end_date="2020-12-31",
            endpoint=ENDPOINT,
        )


@pytest.mark.parametrize("longitude", [-181, 181])
def test_invalid_longitude(longitude):
    """Verify that invalid longitudes are rejected."""

    with pytest.raises(ValueError, match="Longitude"):
        build_nasa_power_url(
            latitude=-35.618688,
            longitude=longitude,
            start_date="1981-01-01",
            end_date="2020-12-31",
            endpoint=ENDPOINT,
        )


def test_invalid_date_range():
    """Verify that reversed date ranges are rejected."""

    with pytest.raises(
        ValueError,
        match="Start date cannot exceed end date",
    ):
        build_nasa_power_url(
            latitude=-35.618688,
            longitude=-57.903981,
            start_date="2020-12-31",
            end_date="1981-01-01",
            endpoint=ENDPOINT,
        )


def test_invalid_date_format():
    """Verify that invalid date formats are rejected."""

    with pytest.raises(ValueError):
        build_nasa_power_url(
            latitude=-35.618688,
            longitude=-57.903981,
            start_date="01/01/1981",
            end_date="2020-12-31",
            endpoint=ENDPOINT,
        )
def test_download_nasa_power_rainfall(monkeypatch, tmp_path):
    """Verify rainfall download orchestration."""

    destination = tmp_path / "06218.json"

    mock_download = Mock(return_value=destination)

    monkeypatch.setattr(
        rainfall,
        "download_file",
        mock_download,
    )

    result = rainfall.download_nasa_power_rainfall(
        latitude=-35.618688,
        longitude=-57.903981,
        start_date="1981-01-01",
        end_date="2020-12-31",
        endpoint=ENDPOINT,
        destination=destination,
        overwrite=True,
        timeout=180,
    )

    expected_url = rainfall.build_nasa_power_url(
        latitude=-35.618688,
        longitude=-57.903981,
        start_date="1981-01-01",
        end_date="2020-12-31",
        endpoint=ENDPOINT,
    )

    mock_download.assert_called_once_with(
        url=expected_url,
        destination=destination,
        overwrite=True,
        timeout=180,
    )

    assert result == destination


def test_download_rejects_invalid_coordinates(
    monkeypatch, tmp_path
):
    """Verify that invalid coordinates prevent downloads."""

    mock_download = Mock()

    monkeypatch.setattr(
        rainfall,
        "download_file",
        mock_download,
    )

    with pytest.raises(ValueError):
        rainfall.download_nasa_power_rainfall(
            latitude=91,
            longitude=-57.903981,
            start_date="1981-01-01",
            end_date="2020-12-31",
            endpoint=ENDPOINT,
            destination=tmp_path / "invalid.json",
        )

    mock_download.assert_not_called()


@pytest.fixture
def sample_rainfall_response():
    return {
        "header": {
            "fill_value": -999.0,
        },
        "properties": {
            "parameter": {
                "PRECTOTCORR": {
                    "19810103": 0.0,
                    "19810101": 0.98,
                    "19810102": 7.22,
                    "19810104": -999.0,
                }
            }
        },
    }


def test_load_nasa_power_rainfall(
    tmp_path,
    sample_rainfall_response,
):
    file_path = tmp_path / "06218.json"

    file_path.write_text(
        json.dumps(sample_rainfall_response),
        encoding="utf-8",
    )

    result = rainfall.load_nasa_power_rainfall(file_path)

    assert result == sample_rainfall_response


def test_load_rejects_invalid_json_structure(tmp_path):
    file_path = tmp_path / "invalid.json"

    file_path.write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError):
        rainfall.load_nasa_power_rainfall(file_path)


def test_clean_nasa_power_rainfall(sample_rainfall_response):
    result = rainfall.clean_nasa_power_rainfall(
        sample_rainfall_response,
        department_id="06218",
    )

    assert len(result) == 4

    assert list(result.columns) == [
        "georef_department_id",
        "date",
        "rainfall_mm",
    ]

    assert result["georef_department_id"].eq("06218").all()

    assert result["date"].is_monotonic_increasing

    assert result.loc[0, "date"] == pd.Timestamp("1981-01-01")
    assert result.loc[0, "rainfall_mm"] == 0.98
    assert result.loc[1, "rainfall_mm"] == 7.22
    assert result.loc[2, "rainfall_mm"] == 0.0
    assert pd.isna(result.loc[3, "rainfall_mm"])


def test_clean_rejects_invalid_department_id(
    sample_rainfall_response,
):
    with pytest.raises(ValueError):
        rainfall.clean_nasa_power_rainfall(
            sample_rainfall_response,
            department_id="6218",
        )


def test_clean_rejects_invalid_response_structure():
    with pytest.raises(ValueError):
        rainfall.clean_nasa_power_rainfall(
            {},
            department_id="06218",
        )


def test_clean_rejects_empty_rainfall_records(
    sample_rainfall_response,
):
    sample_rainfall_response["properties"]["parameter"][
        "PRECTOTCORR"
    ] = {}

    with pytest.raises(ValueError):
        rainfall.clean_nasa_power_rainfall(
            sample_rainfall_response,
            department_id="06218",
        )


@pytest.fixture
def valid_daily_rainfall():
    return pd.DataFrame({
        "georef_department_id": ["06218"] * 3,
        "date": pd.date_range(
            "2020-01-01",
            periods=3,
            freq="D",
        ),
        "rainfall_mm": [0.0, 5.2, 12.4],
    })


def test_validate_rainfall_data(valid_daily_rainfall):
    report = rainfall.validate_rainfall_data(
        valid_daily_rainfall,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert report["passed"] is True
    assert report["total_observations"] == 3
    assert report["expected_observations"] == 3
    assert report["zero_rainfall_days"] == 1
    assert report["missing_dates"] == 0
    assert report["duplicate_dates"] == 0


def test_validate_detects_missing_dates(valid_daily_rainfall):
    data = valid_daily_rainfall.drop(index=1)

    report = rainfall.validate_rainfall_data(
        data,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert report["missing_dates"] == 1
    assert report["passed"] is False


def test_validate_detects_duplicate_dates(valid_daily_rainfall):
    data = pd.concat(
        [valid_daily_rainfall, valid_daily_rainfall.iloc[[0]]],
        ignore_index=True,
    )

    report = rainfall.validate_rainfall_data(
        data,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert report["duplicate_dates"] == 1
    assert report["passed"] is False


@pytest.mark.parametrize(
    "value, expected_check",
    [
        (float("nan"), "missing_rainfall_values"),
        (-5.0, "negative_rainfall_values"),
        (float("inf"), "infinite_rainfall_values"),
    ],
)
def test_validate_detects_invalid_rainfall(
    valid_daily_rainfall,
    value,
    expected_check,
):
    valid_daily_rainfall.loc[1, "rainfall_mm"] = value

    report = rainfall.validate_rainfall_data(
        valid_daily_rainfall,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert report[expected_check] == 1
    assert report["passed"] is False


def test_validate_rejects_missing_columns(valid_daily_rainfall):
    data = valid_daily_rainfall.drop(columns=["rainfall_mm"])

    with pytest.raises(ValueError):
        rainfall.validate_rainfall_data(
            data,
            start_date="2020-01-01",
            end_date="2020-01-03",
        )


def test_validate_rejects_multiple_departments(
    valid_daily_rainfall,
):
    valid_daily_rainfall.loc[1, "georef_department_id"] = "06007"

    with pytest.raises(ValueError):
        rainfall.validate_rainfall_data(
            valid_daily_rainfall,
            start_date="2020-01-01",
            end_date="2020-01-03",
        )


def test_validate_detects_unexpected_dates(valid_daily_rainfall):
    valid_daily_rainfall.loc[2, "date"] = pd.Timestamp("2020-01-04")

    report = rainfall.validate_rainfall_data(
        valid_daily_rainfall,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert report["unexpected_dates"] == 1
    assert report["missing_dates"] == 1
    assert report["passed"] is False


@pytest.fixture
def sample_rainfall_locations():
    return pd.DataFrame({
        "georef_department_id": [
            "06007", "06007", "06218"
        ],
        "georef_department_name": [
            "Adolfo Alsina", "Adolfo Alsina", "Chascomús"
        ],
        "latitude": [
            -37.196762, -37.196762, -35.618688
        ],
        "longitude": [
            -63.056055, -63.056055, -57.903981
        ],
    })


def test_prepare_rainfall_locations(sample_rainfall_locations):
    result = rainfall.prepare_rainfall_locations(
        sample_rainfall_locations
    )

    assert len(result) == 2
    assert result["georef_department_id"].tolist() == [
        "06007", "06218"
    ]
    assert result["georef_department_id"].is_unique


def test_prepare_locations_rejects_missing_columns(
    sample_rainfall_locations,
):
    data = sample_rainfall_locations.drop(
        columns=["latitude"]
    )

    with pytest.raises(ValueError):
        rainfall.prepare_rainfall_locations(data)


def test_prepare_locations_rejects_missing_values(
    sample_rainfall_locations,
):
    sample_rainfall_locations.loc[0, "latitude"] = None

    with pytest.raises(ValueError):
        rainfall.prepare_rainfall_locations(
            sample_rainfall_locations
        )


def test_prepare_locations_rejects_invalid_id(
    sample_rainfall_locations,
):
    sample_rainfall_locations.loc[
        0, "georef_department_id"
    ] = "6007"

    with pytest.raises(ValueError):
        rainfall.prepare_rainfall_locations(
            sample_rainfall_locations
        )


@pytest.mark.parametrize(
    "column, value",
    [
        ("latitude", 91),
        ("latitude", -91),
        ("longitude", 181),
        ("longitude", -181),
    ],
)
def test_prepare_locations_rejects_invalid_coordinates(
    sample_rainfall_locations,
    column,
    value,
):
    sample_rainfall_locations.loc[0, column] = value

    with pytest.raises(ValueError):
        rainfall.prepare_rainfall_locations(
            sample_rainfall_locations
        )


def test_prepare_locations_rejects_conflicting_coordinates(
    sample_rainfall_locations,
):
    sample_rainfall_locations.loc[1, "latitude"] = -38.0

    with pytest.raises(ValueError):
        rainfall.prepare_rainfall_locations(
            sample_rainfall_locations
        )


def test_prepare_locations_rejects_empty_data(
    sample_rainfall_locations,
):
    empty_data = sample_rainfall_locations.iloc[0:0]

    with pytest.raises(ValueError):
        rainfall.prepare_rainfall_locations(empty_data)


@pytest.fixture
def batch_agricultural_data():
    return pd.DataFrame({
        "georef_department_id": [
            "06007", "06007", "06218"
        ],
        "georef_department_name": [
            "Adolfo Alsina",
            "Adolfo Alsina",
            "Chascomús",
        ],
        "latitude": [
            -37.196762,
            -37.196762,
            -35.618688,
        ],
        "longitude": [
            -63.056055,
            -63.056055,
            -57.903981,
        ],
    })


def test_download_rainfall_batch(
    batch_agricultural_data,
    tmp_path,
    monkeypatch,
):
    mock_download = Mock()

    monkeypatch.setattr(
        rainfall,
        "download_nasa_power_rainfall",
        mock_download,
    )

    report = rainfall.download_rainfall_batch(
        agricultural_data=batch_agricultural_data,
        start_date="19810101",
        end_date="20201231",
        endpoint=ENDPOINT,
        destination_dir=tmp_path,
    )

    assert mock_download.call_count == 2
    assert report["total_locations"] == 2
    assert report["downloaded_count"] == 2
    assert report["skipped_count"] == 0
    assert report["failed_count"] == 0
    assert report["passed"] is True


def test_batch_skips_existing_files(
    batch_agricultural_data,
    tmp_path,
    monkeypatch,
):
    existing_file = tmp_path / "06007.json"
    existing_file.write_text("{}", encoding="utf-8")

    mock_download = Mock()

    monkeypatch.setattr(
        rainfall,
        "download_nasa_power_rainfall",
        mock_download,
    )

    report = rainfall.download_rainfall_batch(
        agricultural_data=batch_agricultural_data,
        start_date="19810101",
        end_date="20201231",
        endpoint=ENDPOINT,
        destination_dir=tmp_path,
    )

    assert mock_download.call_count == 1
    assert report["downloaded_count"] == 1
    assert report["skipped_count"] == 1
    assert report["skipped"] == ["06007"]
    assert report["passed"] is True


def test_batch_overwrites_existing_files(
    batch_agricultural_data,
    tmp_path,
    monkeypatch,
):
    existing_file = tmp_path / "06007.json"
    existing_file.write_text("{}", encoding="utf-8")

    mock_download = Mock()

    monkeypatch.setattr(
        rainfall,
        "download_nasa_power_rainfall",
        mock_download,
    )

    report = rainfall.download_rainfall_batch(
        agricultural_data=batch_agricultural_data,
        start_date="19810101",
        end_date="20201231",
        endpoint=ENDPOINT,
        destination_dir=tmp_path,
        overwrite=True,
    )

    assert mock_download.call_count == 2
    assert report["downloaded_count"] == 2
    assert report["skipped_count"] == 0
    assert report["passed"] is True

    assert all(
        call.kwargs["overwrite"] is True
        for call in mock_download.call_args_list
    )


def test_batch_continues_after_failed_download(
    batch_agricultural_data,
    tmp_path,
    monkeypatch,
):
    mock_download = Mock(
        side_effect=[
            TimeoutError("Simulated connection failure"),
            None,
        ]
    )

    monkeypatch.setattr(
        rainfall,
        "download_nasa_power_rainfall",
        mock_download,
    )

    report = rainfall.download_rainfall_batch(
        agricultural_data=batch_agricultural_data,
        start_date="19810101",
        end_date="20201231",
        endpoint=ENDPOINT,
        destination_dir=tmp_path,
    )

    assert mock_download.call_count == 2
    assert report["downloaded_count"] == 1
    assert report["failed_count"] == 1
    assert report["passed"] is False

    assert (
        report["failed"][0]["georef_department_id"]
        == "06007"
    )

    assert report["downloaded"] == ["06218"]


@pytest.fixture
def batch_processing_locations():
    return pd.DataFrame({
        "georef_department_id": ["06007", "06218"],
        "georef_department_name": [
            "Adolfo Alsina",
            "Chascomús",
        ],
        "latitude": [-37.19, -35.61],
        "longitude": [-63.05, -57.90],
    })


@pytest.fixture
def batch_processing_files(tmp_path):
    response = {
        "header": {
            "fill_value": -999.0,
        },
        "properties": {
            "parameter": {
                "PRECTOTCORR": {
                    "20200101": 2.5,
                    "20200102": 0.0,
                    "20200103": 8.2,
                }
            }
        },
    }

    for department_id in ["06007", "06218"]:
        file_path = tmp_path / f"{department_id}.json"

        file_path.write_text(
            json.dumps(response),
            encoding="utf-8",
        )

    return tmp_path


def test_process_rainfall_batch(
    batch_processing_locations,
    batch_processing_files,
):
    data, report = rainfall.process_rainfall_batch(
        agricultural_data=batch_processing_locations,
        source_dir=batch_processing_files,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert len(data) == 6
    assert report["expected_locations"] == 2
    assert report["processed_locations"] == 2
    assert report["expected_observations"] == 6
    assert report["total_observations"] == 6
    assert report["duplicate_keys"] == 0
    assert report["failed_locations_count"] == 0
    assert report["passed"] is True


def test_process_batch_handles_missing_file(
    batch_processing_locations,
    batch_processing_files,
):
    (batch_processing_files / "06007.json").unlink()

    data, report = rainfall.process_rainfall_batch(
        agricultural_data=batch_processing_locations,
        source_dir=batch_processing_files,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert len(data) == 3
    assert report["processed_locations"] == 1
    assert report["failed_locations_count"] == 1

    assert (
        report["failed_locations"][0]["georef_department_id"]
        == "06007"
    )

    assert report["passed"] is False


def test_process_batch_rejects_invalid_rainfall(
    batch_processing_locations,
    batch_processing_files,
):
    file_path = batch_processing_files / "06007.json"

    response = json.loads(
        file_path.read_text(encoding="utf-8")
    )

    response["properties"]["parameter"][
        "PRECTOTCORR"
    ]["20200101"] = -5.0

    file_path.write_text(
        json.dumps(response),
        encoding="utf-8",
    )

    data, report = rainfall.process_rainfall_batch(
        agricultural_data=batch_processing_locations,
        source_dir=batch_processing_files,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert len(data) == 3
    assert report["processed_locations"] == 1
    assert report["failed_locations_count"] == 1
    assert report["passed"] is False


def test_process_batch_handles_all_missing_files(
    batch_processing_locations,
    tmp_path,
):
    data, report = rainfall.process_rainfall_batch(
        agricultural_data=batch_processing_locations,
        source_dir=tmp_path,
        start_date="2020-01-01",
        end_date="2020-01-03",
    )

    assert data.empty
    assert report["processed_locations"] == 0
    assert report["failed_locations_count"] == 2
    assert report["total_observations"] == 0
    assert report["passed"] is False


