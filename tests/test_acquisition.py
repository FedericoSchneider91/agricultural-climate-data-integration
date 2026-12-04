"""Automated tests for the data acquisition module."""

from unittest.mock import patch

import pytest
import requests

from agro_data.acquisition import download_file


def test_successful_download(tmp_path):
    """Verify that a file is downloaded correctly."""

    destination = tmp_path / "raw" / "sample.csv"
    content = b"municipality,yield\nPergamino,3500\n"

    with patch("agro_data.acquisition.requests.get") as mock_get:
        response = mock_get.return_value.__enter__.return_value
        response.iter_content.return_value = [content]

        result = download_file(
            "https://example.com/sample.csv",
            destination,
        )

    assert result == destination
    assert destination.exists()
    assert destination.read_bytes() == content
    assert not destination.with_suffix(".csv.part").exists()


def test_existing_file_is_preserved(tmp_path):
    """Verify that existing files are not downloaded again."""

    destination = tmp_path / "sample.csv"
    destination.write_bytes(b"existing data")

    with patch("agro_data.acquisition.requests.get") as mock_get:
        result = download_file(
            "https://example.com/sample.csv",
            destination,
        )

        mock_get.assert_not_called()

    assert result == destination
    assert destination.read_bytes() == b"existing data"


def test_overwrite_existing_file(tmp_path):
    """Verify that overwrite replaces an existing file."""

    destination = tmp_path / "sample.csv"
    destination.write_bytes(b"old data")

    with patch("agro_data.acquisition.requests.get") as mock_get:
        response = mock_get.return_value.__enter__.return_value
        response.iter_content.return_value = [b"new data"]

        download_file(
            "https://example.com/sample.csv",
            destination,
            overwrite=True,
        )

    assert destination.read_bytes() == b"new data"


def test_empty_download(tmp_path):
    """Verify that empty downloads are rejected."""

    destination = tmp_path / "sample.csv"

    with patch("agro_data.acquisition.requests.get") as mock_get:
        response = mock_get.return_value.__enter__.return_value
        response.iter_content.return_value = []

        with pytest.raises(ValueError, match="empty"):
            download_file(
                "https://example.com/sample.csv",
                destination,
            )

    assert not destination.exists()
    assert not destination.with_suffix(".csv.part").exists()


def test_http_error(tmp_path):
    """Verify that HTTP errors are handled correctly."""

    destination = tmp_path / "sample.csv"

    with patch("agro_data.acquisition.requests.get") as mock_get:
        response = mock_get.return_value.__enter__.return_value
        response.raise_for_status.side_effect = requests.HTTPError(
            "HTTP error"
        )

        with pytest.raises(requests.HTTPError):
            download_file(
                "https://example.com/sample.csv",
                destination,
            )

    assert not destination.exists()
    assert not destination.with_suffix(".csv.part").exists()


def test_interrupted_download(tmp_path):
    """Verify that incomplete downloads are removed."""

    destination = tmp_path / "sample.csv"

    def interrupted_content():
        yield b"partial data"
        raise requests.ConnectionError("Connection interrupted")

    with patch("agro_data.acquisition.requests.get") as mock_get:
        response = mock_get.return_value.__enter__.return_value
        response.iter_content.return_value = interrupted_content()

        with pytest.raises(requests.ConnectionError):
            download_file(
                "https://example.com/sample.csv",
                destination,
            )

    assert not destination.exists()
    assert not destination.with_suffix(".csv.part").exists()