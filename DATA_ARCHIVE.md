# Raw Data Archive

## Purpose

This archive preserves the original source datasets used to generate the validated agricultural and climate database.

It provides an alternative data acquisition method when external services are temporarily unavailable and supports reproducibility when upstream datasets or API responses change.

## Archive Information

| Attribute | Value |
|---|---|
| Archive filename | `agricultural_climate_raw_data_v1.0.zip` |
| Archive version | 1.0 |
| Archive creation date | 2026-12-08 |
| Total files | 104 |
| Uncompressed size | 38,800,484 bytes |
| Compressed size | 7,332,047 bytes |
| Checksum algorithm | SHA-256 |

## Archive Contents

| Source | Format | Files | Inferred acquisition date |
|---|---|---:|---|
| MAGyP — Estimaciones Agrícolas | CSV | 1 | 2026-12-04 |
| Georef Argentina | JSON | 1 | 2026-12-04 |
| NASA POWER | JSON | 102 | 2026-12-06 |
| **Total** | | **104** | |

Acquisition dates are inferred from local file timestamps and are distinct from official dataset release dates.

Detailed source metadata is maintained in [`config/sources.json`](config/sources.json).

## Directory Structure

```text
raw/
├── estimaciones-agricolas-2026-03.csv
├── georef_departments_buenos_aires.json
└── nasa_power/
    └── 102 original API response files
```

## External Service Availability

During clean-environment reproducibility testing on December 7 and 8, 2026, the Georef API returned HTTP 521 errors, preventing fresh acquisition of geographic reference data.

The previously acquired geographic source file was used to continue the reproducibility assessment without modifying the underlying data or processing logic.

On December 11, 2026, the configured Georef API endpoint was successfully validated.

| Validation | Result |
|---|---|
| HTTP response | 200 OK |
| Municipalities returned | 135 |
| Matching administrative identifiers | 135 |
| Municipality name differences | 0 |
| Centroid coordinate differences | 0 |
| Raw JSON byte-for-byte equivalence | PASSED |
| Original source preservation | PASSED |

The live API response was identical to the retained geographic source file.

Reference SHA-256 checksum:

`639bb9a61fcedc15daa406133a7f1b4f02adadaa57c18112df774295f10ea55f`

The archive remains necessary to support exact source reproduction independently of external service availability and future source revisions.

## Archive Validation

The archive was subjected to the following quality checks:

| Validation | Result |
|---|---|
| File count | PASSED |
| Directory structure | PASSED |
| ZIP integrity | PASSED |
| Content comparison against original files | PASSED |
| SHA-256 checksum verification | PASSED |
| NASA POWER metadata consistency | PASSED |

## Reproducibility Assessment

A separate repository clone and newly created Python virtual environment were used to assess reproducibility.

| Validation | Result |
|---|---|
| Package installation | PASSED |
| Dependency consistency | PASSED |
| Automated tests | 172 passed |
| Database generation | PASSED |
| Total database records | 1,491,967 |
| Database table content comparison | PASSED — all six tables |
| SQLite structural integrity | PASSED |
| Foreign key violations | 0 |
| Jupyter notebook execution | PASSED |

The processing workflow was successfully reproduced using locally available source files.

Fresh acquisition of the geographic reference dataset was subsequently validated on December 11, 2026, confirming exact equivalence with the retained source.

Complete fresh acquisition from all external providers in a single end-to-end execution remains unverified.

## Archive-Based Reproducibility Validation

On December 8, 2026, the raw data archive was extracted
into a separate repository environment after removing
previously generated datasets and database outputs from
their active locations.

The complete processing pipeline was executed using
the archived source files.

| Validation | Result |
|---|---|
| Archive extraction | PASSED |
| Raw source files restored | 104 |
| Complete pipeline execution | PASSED |
| Database records reproduced | 1,491,967 |
| Database tables compared | 6 |
| Record count differences | 0 |
| Table content differences detected | 0 |
| SQLite structural integrity | PASSED |
| Foreign key violations | 0 |

The regenerated database matched the original validated
database in record counts and bidirectional table
content comparisons.

These results demonstrate archive-based database
reproducibility independently of fresh external data
acquisition.

Fresh geographic data acquisition has been independently
validated. Complete fresh acquisition from all external
providers in a single end-to-end execution remains
unverified.

## Data Attribution

Agricultural statistics are provided by MAGyP under the CC BY 4.0 license.

Geographic reference information is provided by Georef Argentina under the CC BY 4.0 license.

Daily precipitation estimates are provided by NASA POWER, using MERRA-2 data.

NASA POWER referencing and redistribution guidelines are available at:

https://power.larc.nasa.gov/docs/referencing/

Source-specific attribution and usage conditions remain applicable to all archived datasets.

## Archive Distribution

The archive is maintained separately from the Git source-code history.

The downloadable archive and its accompanying SHA-256 checksum file are intended to be distributed as versioned release assets, subject to applicable source redistribution conditions.