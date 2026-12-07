"""Tests for SQLite database creation and data insertion."""

from contextlib import closing
import sqlite3

import pandas as pd
import pytest

import json

from agro_data.database import (
    connect_database,
    create_database_schema,
    insert_dataframe,
    prepare_reference_tables,
    build_database,
)


@pytest.fixture
def connection(tmp_path):
    """Create an isolated SQLite database for testing."""

    database_path = tmp_path / "test.db"

    with closing(connect_database(database_path)) as conn:
        create_database_schema(conn)
        yield conn


def test_connect_database_creates_parent_directory(tmp_path):
    database_path = tmp_path / "processed" / "test.db"

    with closing(connect_database(database_path)):
        assert database_path.is_file()


def test_foreign_keys_enabled(connection):
    result = connection.execute(
        "PRAGMA foreign_keys"
    ).fetchone()[0]

    assert result == 1


def test_create_database_schema(connection):
    tables = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        """
    ).fetchall()

    actual_tables = {row[0] for row in tables}

    expected_tables = {
        "ora_regions",
        "municipalities",
        "agricultural_data",
        "daily_rainfall",
        "historical_calendars",
        "study_calendars",
    }

    assert actual_tables == expected_tables


def test_insert_dataframe(connection):
    data = pd.DataFrame({
        "ora_zone": ["PERG", "TLAU"],
        "region_name": [
            "Buenos Aires Norte",
            "Buenos Aires Oeste",
        ],
    })

    inserted = insert_dataframe(
        connection,
        "ora_regions",
        data,
        batch_size=1,
    )

    count = connection.execute(
        "SELECT COUNT(*) FROM ora_regions"
    ).fetchone()[0]

    assert inserted == 2
    assert count == 2


def test_insert_dataframe_invalid_table(connection):
    with pytest.raises(ValueError, match="Unsupported table"):
        insert_dataframe(
            connection,
            "invalid_table",
            pd.DataFrame({"value": [1]}),
        )


def test_insert_dataframe_missing_columns(connection):
    data = pd.DataFrame({
        "ora_zone": ["PERG"],
    })

    with pytest.raises(ValueError, match="Missing columns"):
        insert_dataframe(
            connection,
            "ora_regions",
            data,
        )


def test_insert_dataframe_invalid_batch_size(connection):
    with pytest.raises(ValueError, match="Batch size"):
        insert_dataframe(
            connection,
            "ora_regions",
            pd.DataFrame(),
            batch_size=0,
        )


def test_insert_dataframe_empty_data(connection):
    inserted = insert_dataframe(
        connection,
        "ora_regions",
        pd.DataFrame(),
    )

    assert inserted == 0


def test_duplicate_primary_key_rejected(connection):
    data = pd.DataFrame({
        "ora_zone": ["PERG", "PERG"],
        "region_name": [
            "Buenos Aires Norte",
            "Duplicate region",
        ],
    })

    with pytest.raises(sqlite3.IntegrityError):
        with connection:
            insert_dataframe(
                connection,
                "ora_regions",
                data,
            )

    count = connection.execute(
        "SELECT COUNT(*) FROM ora_regions"
    ).fetchone()[0]

    assert count == 0


def test_invalid_foreign_key_rejected(connection):
    data = pd.DataFrame({
        "georef_department_id": ["06007"],
        "date": ["2010-01-01"],
        "rainfall_mm": [10.0],
    })

    with pytest.raises(sqlite3.IntegrityError):
        insert_dataframe(
            connection,
            "daily_rainfall",
            data,
        )


def test_nullable_region_and_identifier_preservation(connection):
    data = pd.DataFrame({
        "georef_department_id": ["06028"],
        "georef_department_name": ["Almirante Brown"],
        "municipio_id": ["060028"],
        "municipio_nombre": ["Almirante Brown"],
        "provincia_id": ["06"],
        "provincia": ["Buenos Aires"],
        "latitude": [-34.8],
        "longitude": [-58.4],
        "ora_zone": [pd.NA],
        "assignment_status": ["unassigned"],
    })

    insert_dataframe(
        connection,
        "municipalities",
        data,
    )

    result = connection.execute(
        """
        SELECT
            georef_department_id,
            municipio_id,
            provincia_id,
            ora_zone
        FROM municipalities
        """
    ).fetchone()

    assert result == ("06028", "060028", "06", None)


@pytest.fixture
def database_sources(tmp_path):
    """Create controlled source datasets for integration tests."""

    geographic_path = tmp_path / "geographic.json"
    region_mapping_path = tmp_path / "regions.csv"
    interim_dir = tmp_path / "interim"

    interim_dir.mkdir()

    geographic_data = {
        "departamentos": [
            {
                "id": "06007",
                "nombre": "Adolfo Alsina",
                "centroide": {
                    "lat": -37.19,
                    "lon": -63.05,
                },
                "provincia": {
                    "id": "06",
                    "nombre": "Buenos Aires",
                },
            }
        ]
    }

    geographic_path.write_text(
        json.dumps(geographic_data),
        encoding="utf-8",
    )

    pd.DataFrame({
        "municipio_id": ["060007"],
        "municipio_nombre": ["Adolfo Alsina"],
        "ora_zone": ["Buenos Aires Oeste"],
        "assignment_status": ["working_assignment"],
    }).to_csv(region_mapping_path, index=False)

    pd.DataFrame({
        "cultivo": ["soja 1ra"],
        "anio": [2010],
        "campania": ["2010/2011"],
        "provincia": ["Buenos Aires"],
        "provincia_id": ["06"],
        "departamento": ["Adolfo Alsina"],
        "departamento_id": ["06007"],
        "georef_department_id": ["06007"],
        "geographic_id_harmonized": [False],
        "superficie_sembrada_ha": [1000],
        "superficie_cosechada_ha": [950],
        "produccion_tm": [2850],
        "rendimiento_kgxha": [3000],
    }).to_csv(
        interim_dir / "agricultural_regional.csv",
        index=False,
    )

    pd.DataFrame({
        "georef_department_id": ["06007"],
        "date": ["2010-11-01"],
        "rainfall_mm": [12.5],
    }).to_csv(
        interim_dir / "rainfall_clean.csv",
        index=False,
    )

    for filename, year in [
        ("historical_calendars.csv", 1981),
        ("study_calendars.csv", 2010),
    ]:
        pd.DataFrame({
            "campania": [
                f"{year}/{str(year + 1)[-2:]}"
            ],
            "ora_zone": ["TLAU"],
            "crop_start": [f"{year}-11-01"],
            "crop_end": [f"{year + 1}-03-31"],
            "D_start": [f"{year + 1}-01-19"],
            "D_end": [f"{year + 1}-03-05"],
            "E_start": [f"{year + 1}-03-21"],
            "E_end": [f"{year + 1}-03-31"],
            "C_duration_days": [151],
            "D_duration_days": [46],
            "E_duration_days": [11],
            "N_duration_days": [94],
        }).to_csv(
            interim_dir / filename,
            index=False,
        )

    return {
        "database_path": tmp_path / "processed" / "test.db",
        "interim_dir": interim_dir,
        "geographic_path": geographic_path,
        "region_mapping_path": region_mapping_path,
    }


def test_prepare_reference_tables(database_sources):
    regions, municipalities = prepare_reference_tables(
        database_sources["geographic_path"],
        database_sources["region_mapping_path"],
    )

    assert len(regions) == 1
    assert len(municipalities) == 1

    assert regions.iloc[0]["ora_zone"] == "TLAU"

    municipality = municipalities.iloc[0]

    assert municipality["georef_department_id"] == "06007"
    assert municipality["municipio_id"] == "060007"
    assert municipality["ora_zone"] == "TLAU"


def test_build_database(database_sources):
    counts = build_database(**database_sources)

    assert counts == {
        "ora_regions": 1,
        "municipalities": 1,
        "agricultural_data": 1,
        "daily_rainfall": 1,
        "historical_calendars": 1,
        "study_calendars": 1,
    }

    database_path = database_sources["database_path"]

    assert database_path.is_file()

    with closing(connect_database(database_path)) as conn:
        for table_name, expected_count in counts.items():
            actual_count = conn.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]

            assert actual_count == expected_count

        assert conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0] == "ok"

        assert conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == []

        rainfall = conn.execute(
            """
            SELECT georef_department_id, date, rainfall_mm
            FROM daily_rainfall
            """
        ).fetchone()

        assert rainfall == ("06007", "2010-11-01", 12.5)


def test_build_database_overwrite_protection(database_sources):
    build_database(**database_sources)

    with pytest.raises(FileExistsError):
        build_database(**database_sources)


def test_build_database_overwrite_allowed(database_sources):
    build_database(**database_sources)

    counts = build_database(
        **database_sources,
        overwrite=True,
    )

    assert counts["agricultural_data"] == 1
    assert counts["daily_rainfall"] == 1


def test_build_database_missing_source(database_sources):
    rainfall_path = (
        database_sources["interim_dir"]
        / "rainfall_clean.csv"
    )

    rainfall_path.unlink()

    with pytest.raises(
        FileNotFoundError,
        match="Missing source dataset",
    ):
        build_database(**database_sources)

    assert not database_sources["database_path"].exists()


def test_build_database_failure_cleanup(database_sources):
    rainfall_path = (
        database_sources["interim_dir"]
        / "rainfall_clean.csv"
    )

    rainfall = pd.read_csv(
        rainfall_path,
        dtype={"georef_department_id": "string"},
    )

    rainfall["rainfall_mm"] = -10.0
    rainfall.to_csv(rainfall_path, index=False)

    with pytest.raises(sqlite3.IntegrityError):
        build_database(**database_sources)

    database_path = database_sources["database_path"]

    temporary_path = database_path.with_suffix(
        database_path.suffix + ".part"
    )

    assert not database_path.exists()
    assert not temporary_path.exists()


def test_failed_overwrite_preserves_database(database_sources):
    build_database(**database_sources)

    database_path = database_sources["database_path"]
    original_content = database_path.read_bytes()

    rainfall_path = (
        database_sources["interim_dir"]
        / "rainfall_clean.csv"
    )

    rainfall = pd.read_csv(
        rainfall_path,
        dtype={"georef_department_id": "string"},
    )

    rainfall["rainfall_mm"] = -10.0
    rainfall.to_csv(rainfall_path, index=False)

    with pytest.raises(sqlite3.IntegrityError):
        build_database(
            **database_sources,
            overwrite=True,
        )

    assert database_path.read_bytes() == original_content

    temporary_path = database_path.with_suffix(
        database_path.suffix + ".part"
    )

    assert not temporary_path.exists()


