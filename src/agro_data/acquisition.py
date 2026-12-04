"""Reusable functions for acquiring raw source data."""

from pathlib import Path

import requests


def download_file(
    url: str,
    destination: str | Path,
    overwrite: bool = False,
    timeout: int = 120,
) -> Path:
    """Download a file and preserve its original contents.

    Parameters
    ----------
    url : str
        Source URL of the file.
    destination : str or Path
        Local path where the file will be saved.
    overwrite : bool, default False
        Whether to replace an existing file.
    timeout : int, default 120
        Request timeout in seconds.

    Returns
    -------
    Path
        Path to the downloaded or existing file.
    """

    destination = Path(destination)

    # Create the destination directory if necessary.
    destination.parent.mkdir(parents=True, exist_ok=True)

    # Avoid downloading an existing file unnecessarily.
    if destination.exists() and not overwrite:
        return destination

    # Use a temporary file to prevent incomplete downloads
    # from being treated as valid source files.
    temporary_file = destination.with_suffix(
        destination.suffix + ".part"
    )

    try:
        with requests.get(
            url,
            stream=True,
            timeout=timeout,
        ) as response:

            response.raise_for_status()

            with temporary_file.open("wb") as file:
                for chunk in response.iter_content(
                    chunk_size=8192
                ):
                    if chunk:
                        file.write(chunk)

        if temporary_file.stat().st_size == 0:
            raise ValueError("The downloaded file is empty.")

        temporary_file.replace(destination)

    except Exception:
        temporary_file.unlink(missing_ok=True)
        raise

    return destination