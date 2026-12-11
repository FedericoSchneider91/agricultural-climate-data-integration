# Agricultural and Climate Data Integration

**First-Season Soybean | Buenos Aires Province, Argentina**

A reproducible data acquisition, cleaning, integration, and quality assurance project that combines agricultural statistics, geographic reference information, daily precipitation estimates, and regional crop calendars into a validated relational database.

## Project Overview

Agricultural and climate datasets frequently differ in geographic identifiers, temporal coverage, data structures, and quality standards.

This project addresses these challenges through a modular Python pipeline that transforms heterogeneous public data sources into a standardized and relationally consistent database suitable for subsequent agricultural and climate analysis.

The project focuses on data preparation, integration, validation, and reproducibility. Statistical modeling, agricultural performance indicators, and rainfall–yield relationships are outside its scope.

## Project at a Glance

| Indicator | Result |
|---|---:|
| Agricultural observations | 1,417 |
| Municipalities in geographic reference data | 135 |
| Agricultural locations | 102 |
| Daily rainfall observations | 1,490,220 |
| Agricultural regions | 5 |
| Historical campaign calendars | 140 |
| Study-period campaign calendars | 50 |
| Database tables | 6 |
| Total database records | 1,491,967 |
| Geographic integration coverage | 100% |
| Rainfall temporal completeness | 100% |
| Agricultural regional assignment coverage | 96.82% |
| Foreign key violations | 0 |
| Automated tests passed | 172 |

These results correspond to the validated local execution of the project using the configured data sources and study scope.

## Project Objectives

- Acquire agricultural, geographic, and climate data from public sources.
- Standardize heterogeneous datasets and geographic identifiers.
- Preserve source information and data traceability.
- Integrate agricultural observations with geographic and regional reference data.
- Generate historical and study-period agricultural calendars.
- Validate daily rainfall coverage and temporal completeness.
- Consolidate standardized datasets into a relational SQLite database.
- Implement automated tests and explicit data quality controls.
- Provide a documented and reproducible data preparation workflow.

## Project Scope

| Dimension | Definition |
|---|---|
| Country | Argentina |
| Province | Buenos Aires |
| Crop | First-season soybean (Soja 1ra) |
| Agricultural campaigns | 2005/06–2019/20 |
| Main study period | 2010/11–2019/20 |
| Historical reference period | 1981/82–2008/09 |
| Daily rainfall coverage | 1981-01-01–2020-12-31 |
| Agricultural spatial resolution | Department / municipality |
| Climate temporal resolution | Daily |
| Agricultural regions | 5 |

Agricultural observations preceding the main study period are retained to support subsequent historical agricultural performance assessments.

## Data Sources

| Source | Provider | Purpose |
|---|---|---|
| [Estimaciones Agrícolas](https://datos.magyp.gob.ar/dataset/estimaciones-agricolas) | MAGyP | Planted area, harvested area, production, and yield |
| [Georef Argentina](https://www.argentina.gob.ar/georef) | Argentine Government | Geographic identifiers, names, and coordinates |
| [NASA POWER](https://power.larc.nasa.gov/) | NASA | Daily corrected precipitation estimates |
| Regional agricultural reference information | Oficina de Riesgo Agropecuario (ORA) | Regional assignments and crop calendars |

External source URLs, acquisition parameters, and destination paths are maintained in [`config/sources.json`](config/sources.json).

The agricultural dataset corresponds to the March 2026 release of Estimaciones Agrícolas, distributed under the CC BY 4.0 license.

### Rainfall Acquisition Configuration

| Parameter | Value |
|---|---|
| Provider | NASA POWER |
| API | Daily Point API |
| Parameter | PRECTOTCORR |
| Community | AG |
| Time standard | LST |
| Start date | 1981-01-01 |
| End date | 2020-12-31 |
| Unit | mm/day |
| Source format | JSON |

API documentation: [NASA POWER Daily API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/).

## Agricultural Regions

The project uses five agricultural reference regions.

| ORA code | Region |
|---|---|
| PERG | Buenos Aires Norte |
| TLAU | Buenos Aires Oeste |
| 25MY | Cuenca del Salado y Depresión de Laprida |
| BALC | Mar y Sierras |
| BBLA | Buenos Aires Sudoeste |

Municipality-to-region assignments are maintained in a dedicated reference dataset.

Municipalities without an established regional assignment are retained and explicitly identified rather than silently excluded.

## Data Processing Workflow

```mermaid
flowchart TD
    A[Public Data Sources] --> B[Data Acquisition]
    B --> C[Raw Data]
    C --> D[Cleaning and Standardization]
    R[Regional Reference Data] --> E[Geographic and Regional Integration]
    D --> E
    R --> F[Calendar Generation]
    D --> G[Rainfall Processing]
    E --> H[Standardized Datasets]
    F --> H
    G --> H
    H --> I[Data Quality Validation]
    I --> J[SQLite Database]
    J --> K[Database Integrity Assessment]
    K --> L[Validated Data Foundation]
```

Automated testing complements the workflow by validating individual functions, integration processes, error handling, database operations, and command-line behavior.

## Repository Structure

```text
agricultural-climate-data-integration/
│
├── config/
│   └── sources.json
│
├── data/
│   └── reference/
│       ├── municipality_ora_mapping.csv
│       └── soybean_reference_calendars.csv
│
├── notebooks/
│   └── 01_data_integration_and_quality_assurance.ipynb
│
├── sql/
│   └── 01_database_quality_control.sql
│
├── src/
│   └── agro_data/
│       ├── __init__.py
│       ├── acquisition.py
│       ├── calendars.py
│       ├── cleaning.py
│       ├── cli.py
│       ├── database.py
│       ├── export.py
│       ├── geography.py
│       ├── pipeline.py
│       ├── rainfall.py
│       └── regions.py
│
├── tests/
│   └── Automated test modules
│
├── .gitignore
├── DATA_ARCHIVE.md
├── pyproject.toml
└── README.md
```

Raw datasets, intermediate outputs, generated databases, virtual environments, and temporary exploration notebooks are excluded from version control.

## Python Package Architecture

| Module | Responsibility |
|---|---|
| acquisition.py | Source file acquisition |
| cleaning.py | Agricultural data cleaning and validation |
| geography.py | Geographic standardization and integration |
| regions.py | Regional assignment and validation |
| rainfall.py | Daily rainfall acquisition, cleaning, and validation |
| calendars.py | Agricultural calendar generation and validation |
| pipeline.py | Processing workflow orchestration |
| export.py | Standardized dataset and quality report exports |
| database.py | Relational database creation and integrity validation |
| cli.py | Command-line interface |

Processing logic is implemented in reusable Python modules rather than embedded exclusively in notebooks.

## Installation

### Requirements

- Python 3.12 or later, as declared in the package metadata.
- Git.
- Internet access for external data acquisition.

The validated development environment uses Python 3.14.10.

### Create a Virtual Environment

From the repository root:

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

### Install the Package

```bash
python -m pip install -e ".[dev]"
```

The development installation includes Jupyter and pytest.

### Verify the Installation

```bash
agro-data --help
```

Alternatively:

```bash
python -m agro_data.cli --help
```

## Data Acquisition

The source datasets can be obtained using either of the following methods.

- **Option A — Direct Source Acquisition:** Retrieve data from the original providers.
- **Option B — Archived Source Data:** Use the preserved source snapshots associated with the validated project release.

Both methods use the same processing and validation pipeline.

### Option A — Direct Source Acquisition

The agricultural and geographic source files must be available locally before executing the complete integration pipeline.

The following Python commands download both files using the configured source URLs.

Run Python from the repository root:

```bash
python
```

Then execute:

```python
import json
from pathlib import Path

from agro_data.acquisition import download_file

with Path("config/sources.json").open(
    encoding="utf-8"
) as file:
    sources = json.load(file)

for source_key in (
    "agricultural_estimates",
    "georef_departments",
):
    source = sources[source_key]

    download_file(
        source["url"],
        Path(source["destination"]),
    )
```

Exit the Python interpreter:

```python
exit()
```

NASA POWER rainfall acquisition is handled by the command-line pipeline when rainfall processing is enabled.

Direct acquisition depends on external service availability. Source revisions and API updates may also affect reproduced results.

### Option B — Archived Source Data

A versioned raw data archive has been prepared to support reproducibility independently of the availability of the original data providers.

The archive contains:

- 1 original agricultural CSV file.
- 1 original geographic JSON file.
- 102 original NASA POWER JSON response files.

The archive preserves the source datasets used to generate the validated project database.

| Release asset | Description |
|---|---|
| `agricultural_climate_raw_data_v1.0.zip` | Original source data archive |
| `agricultural_climate_raw_data_v1.0.sha256` | SHA-256 archive checksum |

Once the release assets are published, download both files from the repository's GitHub Releases section.

Verify the archive checksum before extraction.

Extract the archive into the repository's `data/` directory, preserving the following structure:

```text
data/
└── raw/
    ├── estimaciones-agricolas-2026-03.csv
    ├── georef_departments_buenos_aires.json
    └── nasa_power/
        └── 102 original JSON response files
```

After extraction, proceed directly to the complete pipeline execution.

Do not enable `--overwrite-rainfall` when reproducing the archived source snapshot.

For archive metadata, validation results, source attribution, and reproducibility limitations, see [DATA_ARCHIVE.md](DATA_ARCHIVE.md).

### External Service Availability

Direct source acquisition depends on the availability of external data providers.

During clean-environment reproducibility testing on December 7 and 8, 2026, the Georef API returned HTTP 521 errors.

On December 11, 2026, the configured Georef API endpoint was successfully validated.

The validation confirmed:

- Successful HTTP 200 response.
- Complete coverage of all 135 Buenos Aires municipalities.
- Identical administrative identifiers and municipality names.
- Identical latitude and longitude coordinates.
- Byte-for-byte equivalence with the archived geographic source file.

The versioned raw data archive is retained to support exact source reproduction independently of external service availability and potential future source revisions.

Database reproducibility has been verified through content comparisons across all six relational tables using retained source datasets.

Complete fresh acquisition from all external providers has not yet been independently verified in a single end-to-end execution.

## Execute the Complete Pipeline

From the repository root, with the virtual environment activated:

```bash
python -m agro_data.cli --raw-path data/raw/estimaciones-agricolas-2026-03.csv --geographic-path data/raw/georef_departments_buenos_aires.json --province-id 06 --crop "soja 1ra" --start-year 2005 --end-year 2019 --output-dir data/interim --config-path config/sources.json --regions --region-mapping-path data/reference/municipality_ora_mapping.csv --rainfall --calendars --calendar-reference-path data/reference/soybean_reference_calendars.csv --historical-start-year 1981 --historical-end-year 2008 --study-start-year 2010 --study-end-year 2019 --database --database-path data/processed/agricultural_climate.db
```

The initial execution may require substantial time because rainfall data must be retrieved from an external API.

Existing rainfall downloads can be reused.

To explicitly download rainfall files again, use:

```text
--overwrite-rainfall
```

To explicitly replace an existing generated database, use:

```text
--overwrite-database
```

## Generated Outputs

### Standardized Datasets

The pipeline generates the following CSV files in `data/interim/`:

- agricultural_clean.csv
- agricultural_geographic.csv
- agricultural_regional.csv
- rainfall_clean.csv
- historical_calendars.csv
- study_calendars.csv

### Data Quality Reports

The pipeline also generates structured JSON quality reports for:

- Agricultural data.
- Geographic integration.
- Regional integration.
- Daily rainfall.
- Historical calendars.
- Study-period calendars.

### Integrated Database

The final relational database is generated at:

```text
data/processed/agricultural_climate.db
```

Generated files are maintained locally and are not distributed through Git.

## Relational Database

The SQLite database contains six tables.

| Table | Records | Description |
|---|---:|---|
| agricultural_data | 1,417 | Standardized agricultural observations |
| municipalities | 135 | Geographic and regional reference information |
| ora_regions | 5 | Agricultural region definitions |
| daily_rainfall | 1,490,220 | Daily precipitation estimates |
| historical_calendars | 140 | Historical regional campaign calendars |
| study_calendars | 50 | Study-period regional campaign calendars |
| **Total** | **1,491,967** | |

### Database Relationships

```mermaid
erDiagram
    ORA_REGIONS |o--o{ MUNICIPALITIES : assigns
    MUNICIPALITIES ||--o{ AGRICULTURAL_DATA : contains
    MUNICIPALITIES ||--o{ DAILY_RAINFALL : contains
    ORA_REGIONS ||--o{ HISTORICAL_CALENDARS : defines
    ORA_REGIONS ||--o{ STUDY_CALENDARS : defines
```

Regional assignment is optional for municipalities without an established mapping.

The database implements primary keys, foreign keys, selected indexes, and field-level constraints.

Database creation includes structural integrity and foreign key validation.

## Data Quality Assurance

Data quality controls address the following dimensions:

| Dimension | Validation |
|---|---|
| Completeness | Missing values and expected temporal coverage |
| Uniqueness | Duplicate observation and reference keys |
| Validity | Numeric values, identifiers, coordinates, and dates |
| Consistency | Agricultural and geographic relationships |
| Referential integrity | Foreign key relationships |
| Temporal integrity | Daily rainfall coverage and calendar consistency |
| Traceability | Source identifiers and harmonization information |

### Observed Validation Results

| Quality indicator | Result |
|---|---|
| Geographic integration | 1,417 of 1,417 observations |
| Rainfall coverage | 102 of 102 agricultural locations |
| Daily rainfall completeness | 100% |
| Regionally assigned agricultural observations | 1,372 |
| Regionally unassigned agricultural observations | 45 |
| SQLite structural integrity | PASSED |
| Foreign key integrity | PASSED |
| Foreign key violations | 0 |

Regional assignment coverage is reported separately from geographic integration coverage.

Unassigned regional observations are preserved to maintain transparency regarding dataset coverage.

## Automated Testing

The automated test suite is maintained in the `tests/` directory.

Execute the complete suite from the repository root:

```bash
python -m pytest -v
```

### Observed Test Results

| Metric | Result |
|---|---:|
| Tests executed | 172 |
| Tests passed | 172 |
| Tests failed | 0 |
| Success rate | 100% |

Testing covers reusable processing functions, integration workflows, validation rules, database operations, file exports, and command-line behavior.

A successful test suite does not guarantee complete code coverage or the absence of defects.

## SQL Quality Control

Additional relational quality checks are available in:

[`sql/01_database_quality_control.sql`](sql/01_database_quality_control.sql)

These queries support independent inspection of the generated SQLite database.

## Jupyter Notebook

The curated project notebook is available at:

[`notebooks/01_data_integration_and_quality_assurance.ipynb`](notebooks/01_data_integration_and_quality_assurance.ipynb)

The notebook documents:

- Project objectives and scope.
- Environment configuration.
- Data sources and provenance.
- Source data assessment.
- Cleaning and standardization.
- Geographic and regional integration.
- Rainfall and calendar validation.
- Database integration and quality assurance.
- Automated testing results.
- Final deliverables and methodological limitations.

The notebook demonstrates and documents the implemented workflow while reusable processing logic remains in the Python package.

Generate the required local datasets and database before executing the notebook.

## Methodological Limitations

- Agricultural statistics are aggregated administrative observations and do not represent individual farm-level measurements.
- NASA POWER precipitation values are gridded estimates associated with geographic reference coordinates rather than direct measurements across entire municipalities.
- Geographic identifiers may require harmonization because administrative definitions and source classifications can differ.
- Regional assignments represent a documented working classification and are not available for every municipality.
- Agricultural calendars represent regional reference periods rather than observed planting and harvesting dates for individual fields.
- Source revisions and external API updates may affect independently reproduced results.
- Automated tests and database integrity checks do not eliminate uncertainty in the underlying source data.

## Reproducibility

The repository separates source configuration, reference datasets, reusable processing functions, automated tests, SQL quality checks, and project documentation.

To reproduce the workflow:

1. Obtain the repository.
2. Create and activate a Python virtual environment.
3. Install the package and development dependencies.
4. Obtain the source datasets through direct acquisition or the versioned raw data archive.
5. Execute the complete command-line pipeline.
6. Run the automated test suite.
7. Inspect the generated database using the SQL quality-control queries.
8. Execute the curated Jupyter notebook.

Raw data and generated outputs are excluded from version control to keep the repository focused on reproducible processing logic and essential reference information.

## Technologies

- Python
- pandas
- NumPy
- Requests
- SQLite
- SQL
- pytest
- Jupyter
- Git
- Visual Studio Code

## Conclusion

This project establishes a standardized and validated data foundation for agricultural and climate analysis in Buenos Aires Province.

The integration of public agricultural statistics, geographic information, daily rainfall estimates, and regional agricultural calendars demonstrates a structured approach to heterogeneous data acquisition, transformation, relational integration, and quality assurance.

The resulting database supports subsequent exploratory analysis and statistical modeling while preserving source traceability and explicitly documenting data coverage and methodological limitations.

## Data Attribution

Agricultural data are provided by MAGyP under the CC BY 4.0 license.

Geographic reference information is provided by Georef Argentina under the CC BY 4.0 license.

Daily precipitation estimates are provided by NASA POWER, using MERRA-2 data.

Detailed source attribution, archive metadata, and redistribution considerations are documented in [DATA_ARCHIVE.md](DATA_ARCHIVE.md).

Regional agricultural reference information is based on ORA materials and documented project-specific reference datasets.

Source-specific attribution and usage conditions remain applicable to the underlying datasets.
