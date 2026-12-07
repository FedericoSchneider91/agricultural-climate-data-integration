"""Reusable functions for SQLite database creation and management."""

import sqlite3
from pathlib import Path

import pandas as pd

from contextlib import closing

from agro_data.geography import (
    load_geographic_data,
    clean_geographic_data,
    validate_geographic_data,
)

from agro_data.regions import (
    load_region_mapping,
    clean_region_mapping,
    validate_region_mapping,
)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ora_regions (
    ora_zone TEXT PRIMARY KEY NOT NULL,
    region_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS municipalities (
    georef_department_id TEXT PRIMARY KEY NOT NULL,
    georef_department_name TEXT NOT NULL,
    municipio_id TEXT UNIQUE,
    municipio_nombre TEXT,
    provincia_id TEXT NOT NULL,
    provincia TEXT NOT NULL,
    latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    ora_zone TEXT,
    assignment_status TEXT,
    FOREIGN KEY (ora_zone)
        REFERENCES ora_regions (ora_zone)
);

CREATE TABLE IF NOT EXISTS agricultural_data (
    cultivo TEXT NOT NULL,
    anio INTEGER NOT NULL,
    campania TEXT NOT NULL,
    provincia TEXT NOT NULL,
    provincia_id TEXT NOT NULL,
    departamento TEXT NOT NULL,
    departamento_id TEXT NOT NULL,
    georef_department_id TEXT NOT NULL,
    geographic_id_harmonized INTEGER NOT NULL
        CHECK (geographic_id_harmonized IN (0, 1)),
    superficie_sembrada_ha REAL NOT NULL
        CHECK (superficie_sembrada_ha >= 0),
    superficie_cosechada_ha REAL NOT NULL
        CHECK (superficie_cosechada_ha >= 0),
    produccion_tm REAL NOT NULL
        CHECK (produccion_tm >= 0),
    rendimiento_kgxha REAL NOT NULL
        CHECK (rendimiento_kgxha >= 0),
    PRIMARY KEY (departamento_id, cultivo, anio),
    FOREIGN KEY (georef_department_id)
        REFERENCES municipalities (georef_department_id)
);

CREATE TABLE IF NOT EXISTS daily_rainfall (
    georef_department_id TEXT NOT NULL,
    date TEXT NOT NULL,
    rainfall_mm REAL NOT NULL CHECK (rainfall_mm >= 0),
    PRIMARY KEY (georef_department_id, date),
    FOREIGN KEY (georef_department_id)
        REFERENCES municipalities (georef_department_id)
);

CREATE TABLE IF NOT EXISTS historical_calendars (
    campania TEXT NOT NULL,
    ora_zone TEXT NOT NULL,
    crop_start TEXT NOT NULL,
    crop_end TEXT NOT NULL,
    D_start TEXT NOT NULL,
    D_end TEXT NOT NULL,
    E_start TEXT NOT NULL,
    E_end TEXT NOT NULL,
    C_duration_days INTEGER NOT NULL,
    D_duration_days INTEGER NOT NULL,
    E_duration_days INTEGER NOT NULL,
    N_duration_days INTEGER NOT NULL,
    PRIMARY KEY (campania, ora_zone),
    FOREIGN KEY (ora_zone)
        REFERENCES ora_regions (ora_zone)
);

CREATE TABLE IF NOT EXISTS study_calendars (
    campania TEXT NOT NULL,
    ora_zone TEXT NOT NULL,
    crop_start TEXT NOT NULL,
    crop_end TEXT NOT NULL,
    D_start TEXT NOT NULL,
    D_end TEXT NOT NULL,
    E_start TEXT NOT NULL,
    E_end TEXT NOT NULL,
    C_duration_days INTEGER NOT NULL,
    D_duration_days INTEGER NOT NULL,
    E_duration_days INTEGER NOT NULL,
    N_duration_days INTEGER NOT NULL,
    PRIMARY KEY (campania, ora_zone),
    FOREIGN KEY (ora_zone)
        REFERENCES ora_regions (ora_zone)
);

CREATE INDEX IF NOT EXISTS idx_agricultural_georef
ON agricultural_data (georef_department_id, anio);

CREATE INDEX IF NOT EXISTS idx_municipalities_ora
ON municipalities (ora_zone);
"""


def connect_database(
    database_path: str | Path,
) -> sqlite3.Connection:
    """Open a SQLite connection with foreign key enforcement."""

    database_path = Path(database_path)
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def create_database_schema(
    connection: sqlite3.Connection,
) -> None:
    """Create database tables, constraints and indexes."""

    connection.executescript(SCHEMA_SQL)
    connection.commit()


def prepare_reference_tables(
    geographic_path: str | Path,
    region_mapping_path: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Prepare validated geographic and regional reference tables."""

    geographic = clean_geographic_data(
        load_geographic_data(geographic_path)
    )

    geographic_report = validate_geographic_data(geographic)

    error_keys = [
        "duplicate_department_ids",
        "missing_values",
        "invalid_department_ids",
        "invalid_province_ids",
        "invalid_latitudes",
        "invalid_longitudes",
        "empty_department_names",
    ]

    if geographic.empty or any(
        geographic_report[key] != 0
        for key in error_keys
    ):
        raise ValueError("Geographic data failed validation.")

    regions = clean_region_mapping(
        load_region_mapping(region_mapping_path)
    )

    regional_report = validate_region_mapping(regions)

    if not regional_report["passed"]:
        raise ValueError("Regional mapping failed validation.")

    ora_regions = (
        regions[["ora_zone", "region_name"]]
        .dropna()
        .drop_duplicates()
        .sort_values("ora_zone")
        .reset_index(drop=True)
    )

    if ora_regions["ora_zone"].duplicated().any():
        raise ValueError("Conflicting ORA region names.")

    geographic = geographic.rename(
        columns={
            "departamento_id": "georef_department_id",
            "departamento": "georef_department_name",
        }
    )

    municipalities = geographic.merge(
        regions[
            [
                "georef_department_id",
                "municipio_id",
                "municipio_nombre",
                "ora_zone",
                "assignment_status",
            ]
        ],
        on="georef_department_id",
        how="outer",
        validate="one_to_one",
        indicator=True,
    )

    if municipalities["_merge"].ne("both").any():
        raise ValueError(
            "Geographic and regional reference identifiers do not match."
        )

    municipalities = municipalities.drop(columns="_merge")

    municipalities = municipalities[
        [
            "georef_department_id",
            "georef_department_name",
            "municipio_id",
            "municipio_nombre",
            "provincia_id",
            "provincia",
            "latitude",
            "longitude",
            "ora_zone",
            "assignment_status",
        ]
    ]

    return (
        ora_regions,
        municipalities.sort_values(
            "georef_department_id"
        ).reset_index(drop=True),
    )


def insert_dataframe(
    connection: sqlite3.Connection,
    table_name: str,
    data: pd.DataFrame,
    batch_size: int = 10_000,
) -> int:
    """Insert DataFrame records into an existing SQLite table."""

    allowed_tables = {
        "ora_regions",
        "municipalities",
        "agricultural_data",
        "daily_rainfall",
        "historical_calendars",
        "study_calendars",
    }

    if table_name not in allowed_tables:
        raise ValueError(f"Unsupported table: {table_name}")

    if batch_size <= 0:
        raise ValueError("Batch size must be positive.")

    if data.empty:
        return 0

    table_info = connection.execute(
        f'PRAGMA table_info("{table_name}")'
    ).fetchall()

    table_columns = [row[1] for row in table_info]

    missing_columns = set(table_columns) - set(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing columns for {table_name}: "
            f"{sorted(missing_columns)}"
        )

    columns_sql = ", ".join(
        f'"{column}"' for column in table_columns
    )

    placeholders = ", ".join(
        "?" for _ in table_columns
    )

    insert_sql = (
        f'INSERT INTO "{table_name}" '
        f"({columns_sql}) VALUES ({placeholders})"
    )

    for start in range(0, len(data), batch_size):
        batch = data.iloc[
            start:start + batch_size
        ][table_columns].copy()

        batch = batch.astype(object).where(
            pd.notna(batch),
            None,
        )

        connection.executemany(
            insert_sql,
            batch.itertuples(index=False, name=None),
        )

    return len(data)


def build_database(
    database_path: str | Path,
    interim_dir: str | Path,
    geographic_path: str | Path,
    region_mapping_path: str | Path,
    overwrite: bool = False,
) -> dict[str, int]:
    """Build a SQLite database from validated source datasets."""

    database_path = Path(database_path)
    interim_dir = Path(interim_dir)

    if database_path.exists() and not overwrite:
        raise FileExistsError(
            f"Database already exists: {database_path}"
        )

    source_files = {
        "agricultural_data": "agricultural_regional.csv",
        "daily_rainfall": "rainfall_clean.csv",
        "historical_calendars": "historical_calendars.csv",
        "study_calendars": "study_calendars.csv",
    }

    for filename in source_files.values():
        source_path = interim_dir / filename

        if not source_path.is_file():
            raise FileNotFoundError(
                f"Missing source dataset: {source_path}"
            )

    ora_regions, municipalities = prepare_reference_tables(
        geographic_path,
        region_mapping_path,
    )

    temporary_path = database_path.with_suffix(
        database_path.suffix + ".part"
    )

    if temporary_path.exists():
        raise FileExistsError(
            f"Temporary database already exists: {temporary_path}"
        )

    record_counts = {}

    try:
        with closing(connect_database(temporary_path)) as connection:
            create_database_schema(connection)

            with connection:
                record_counts["ora_regions"] = insert_dataframe(
                    connection,
                    "ora_regions",
                    ora_regions,
                )

                record_counts["municipalities"] = insert_dataframe(
                    connection,
                    "municipalities",
                    municipalities,
                )

                for table_name, filename in source_files.items():
                    source_path = interim_dir / filename

                    record_counts[table_name] = 0

                    chunks = pd.read_csv(
                        source_path,
                        dtype={
                            "provincia_id": "string",
                            "departamento_id": "string",
                            "georef_department_id": "string",
                            "municipio_id": "string",
                        },
                        chunksize=100_000,
                        encoding="utf-8-sig",
                    )

                    for chunk in chunks:
                        if table_name == "agricultural_data":
                            flags = (
                                chunk["geographic_id_harmonized"]
                                .astype("string")
                                .str.strip()
                                .str.lower()
                                .map({
                                    "true": 1,
                                    "false": 0,
                                    "1": 1,
                                    "0": 0,
                                })
                            )

                            if flags.isna().any():
                                raise ValueError(
                                    "Invalid geographic harmonization flags."
                                )

                            chunk["geographic_id_harmonized"] = (
                                flags.astype(int)
                            )

                        record_counts[table_name] += insert_dataframe(
                            connection,
                            table_name,
                            chunk,
                        )

                    if record_counts[table_name] == 0:
                        raise ValueError(
                            f"Empty source dataset: {source_path}"
                        )

                foreign_key_errors = connection.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall()

                if foreign_key_errors:
                    raise ValueError(
                        "Database foreign key validation failed."
                    )

                integrity_result = connection.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]

                if integrity_result != "ok":
                    raise ValueError(
                        f"Database integrity check failed: "
                        f"{integrity_result}"
                    )

        temporary_path.replace(database_path)

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    return record_counts


