"""Command-line interface for agricultural and climate data pipelines."""

import argparse
import json
from pathlib import Path

from agro_data.database import build_database

from agro_data.pipeline import (
    run_agricultural_pipeline,
    run_geographic_pipeline,
    run_rainfall_pipeline,
    run_calendar_pipeline,
    run_regional_pipeline,
)

from agro_data.export import (
    export_agricultural_data,
    export_geographic_data,
    export_rainfall_data,
    export_calendar_data,
    export_regional_data,
)

def main() -> None:
    """Run data processing pipelines from the command line."""

    parser = argparse.ArgumentParser(
        description=(
            "Process and validate agricultural, geographic, "
            "rainfall and campaign calendar data."
        )
    )

    parser.add_argument(
        "--raw-path",
        type=Path,
        default=Path(
            "data/raw/estimaciones-agricolas-2026-03.csv"
        ),
    )

    parser.add_argument(
        "--geographic-path",
        type=Path,
        default=None,
        help="Path to the geographic JSON source file.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/interim"),
    )

    parser.add_argument("--province-id", default="06")
    parser.add_argument("--crop", default="soja 1ra")
    parser.add_argument("--start-year", type=int, default=2005)
    parser.add_argument("--end-year", type=int, default=2019)

    parser.add_argument(
        "--rainfall",
        action="store_true",
        help="Enable rainfall acquisition and processing.",
    )

    parser.add_argument(
        "--config-path",
        type=Path,
        default=Path("config/sources.json"),
        help="Path to the source configuration JSON file.",
    )

    parser.add_argument(
        "--overwrite-rainfall",
        action="store_true",
        help="Download rainfall files again if they already exist.",
    )

    parser.add_argument(
        "--calendars",
        action="store_true",
        help="Generate historical and study campaign calendars.",
    )

    parser.add_argument(
        "--calendar-reference-path",
        type=Path,
        default=Path(
            "data/reference/soybean_reference_calendars.csv"
        ),
        help="Path to the regional soybean reference calendars.",
    )

    parser.add_argument(
        "--historical-start-year",
        type=int,
        default=1981,
    )

    parser.add_argument(
        "--historical-end-year",
        type=int,
        default=2008,
    )

    parser.add_argument(
        "--study-start-year",
        type=int,
        default=2010,
    )

    parser.add_argument(
        "--study-end-year",
        type=int,
        default=2019,
    )
    parser.add_argument(
        "--regions",
        action="store_true",
        help="Integrate agricultural data with ORA regional assignments.",
    )

    parser.add_argument(
        "--region-mapping-path",
        type=Path,
        default=Path(
            "data/reference/municipality_ora_mapping.csv"
        ),
        help="Path to the municipality-to-ORA regional mapping.",
    )

    parser.add_argument(
        "--database",
        action="store_true",
        help="Generate the integrated SQLite database.",
    )

    parser.add_argument(
        "--database-path",
        type=Path,
        default=Path(
            "data/processed/agricultural_climate.db"
        ),
        help="Destination path for the SQLite database.",
    )

    parser.add_argument(
        "--overwrite-database",
        action="store_true",
        help="Replace the existing SQLite database.",
    )


    args = parser.parse_args()

    if args.start_year > args.end_year:
        parser.error("Start year cannot exceed end year.")

    if args.rainfall and args.geographic_path is None:
        parser.error("--rainfall requires --geographic-path.")

    if args.regions and args.geographic_path is None:
        parser.error("--regions requires --geographic-path.")

    if args.regions and not args.region_mapping_path.is_file():
        parser.error("Region mapping file does not exist.")

    if args.overwrite_rainfall and not args.rainfall:
        parser.error("--overwrite-rainfall requires --rainfall.")

    if args.overwrite_database and not args.database:
        parser.error(
            "--overwrite-database requires --database."
        )

    if args.database:
        if args.geographic_path is None:
            parser.error(
                "--database requires --geographic-path."
            )

        if not args.regions:
            parser.error("--database requires --regions.")

        if not args.rainfall:
            parser.error("--database requires --rainfall.")

        if not args.calendars:
            parser.error("--database requires --calendars.")

        if args.database_path.exists() and not args.overwrite_database:
            parser.error(
                "Database already exists. "
                "Use --overwrite-database to replace it."
            )

    if args.calendars:
        if args.historical_start_year > args.historical_end_year:
            parser.error(
                "Historical start year cannot exceed end year."
            )

        if args.study_start_year > args.study_end_year:
            parser.error(
                "Study start year cannot exceed end year."
            )

        if args.historical_end_year >= args.study_start_year:
            parser.error(
                "Historical campaigns must precede study campaigns."
            )

        if not args.calendar_reference_path.is_file():
            parser.error(
                "Calendar reference file does not exist."
            )

    rainfall_config = None

    if args.rainfall:
        try:
            rainfall_config = json.loads(
                args.config_path.read_text(encoding="utf-8")
            )["nasa_power_rainfall"]

            required_keys = {
                "start_date",
                "end_date",
                "endpoint",
                "destination_dir",
                "parameters",
                "community",
                "time_standard",
            }

            missing_keys = required_keys - rainfall_config.keys()

            if missing_keys:
                parser.error(
                    f"Missing rainfall configuration keys: "
                    f"{sorted(missing_keys)}"
                )

        except (OSError, ValueError, KeyError, AttributeError) as error:
            parser.error(f"Invalid rainfall configuration: {error}")

    print("Running agricultural data pipeline...")

    cleaned_data, checks = run_agricultural_pipeline(
        args.raw_path,
        province_id=args.province_id,
        crop=args.crop,
        start_year=args.start_year,
        end_year=args.end_year,
    )

    data_path, report_path = export_agricultural_data(
        cleaned_data,
        checks,
        args.output_dir,
    )

    print("Agricultural pipeline completed.")
    print(f"Observations: {len(cleaned_data)}")
    print(f"Departments: {checks['unique_departments']}")
    print(f"Dataset: {data_path}")
    print(f"Quality report: {report_path}")

    if args.geographic_path is not None:

        print("\nRunning geographic data pipeline...")

        integrated_data, geographic_checks = (
            run_geographic_pipeline(
                agricultural_data=cleaned_data,
                geographic_path=args.geographic_path,
            )
        )

        geographic_data_path, geographic_report_path = (
            export_geographic_data(
                integrated_data,
                geographic_checks,
                args.output_dir,
            )
        )

        print("Geographic pipeline completed.")
        print(f"Observations: {len(integrated_data)}")
        print(
            "Geographic departments: "
            f"{integrated_data['georef_department_id'].nunique()}"
        )
        print(
            "Harmonized observations: "
            f"{integrated_data['geographic_id_harmonized'].sum()}"
        )
        print(f"Dataset: {geographic_data_path}")
        print(f"Quality report: {geographic_report_path}")

        if args.regions:

            print("\nRunning regional data pipeline...")

            regional_data, regional_checks = (
                run_regional_pipeline(
                    agricultural_data=integrated_data,
                    mapping_path=args.region_mapping_path,
                )
            )

            if not regional_checks["passed"]:
                parser.exit(
                    status=1,
                    message="Regional quality control failed.\n",
                )

            regional_data_path, regional_report_path = (
                export_regional_data(
                    integrated_data=regional_data,
                    quality_report=regional_checks,
                    output_dir=args.output_dir,
                )
            )

            print("Regional pipeline completed.")
            print(f"Observations: {len(regional_data)}")
            print(
                "Municipalities: "
                f"{regional_checks['unique_municipalities']}"
            )
            print(
                "Assigned municipalities: "
                f"{regional_checks['assigned_municipalities']}"
            )
            print(
                "Unassigned municipalities: "
                f"{regional_checks['unassigned_municipalities']}"
            )
            print(
                "ORA zones: "
                f"{regional_checks['unique_ora_zones']}"
            )
            print(f"Dataset: {regional_data_path}")
            print(f"Quality report: {regional_report_path}")

        if args.rainfall:

            print("\nRunning rainfall data pipeline...")

            rainfall_data, rainfall_checks = run_rainfall_pipeline(
                agricultural_data=integrated_data,
                start_date=rainfall_config["start_date"],
                end_date=rainfall_config["end_date"],
                endpoint=rainfall_config["endpoint"],
                destination_dir=Path(
                    rainfall_config["destination_dir"]
                ),
                parameters=rainfall_config["parameters"],
                community=rainfall_config["community"],
                time_standard=rainfall_config["time_standard"],
                overwrite=args.overwrite_rainfall,
            )

            if not rainfall_checks["passed"]:
                parser.exit(
                    status=1,
                    message="Rainfall quality control failed.\n",
                )

            rainfall_data_path, rainfall_report_path = (
                export_rainfall_data(
                    rainfall_data=rainfall_data,
                    quality_report=rainfall_checks,
                    output_dir=args.output_dir,
                )
            )

            download_report = rainfall_checks["download_report"]

            print("Rainfall pipeline completed.")
            print(f"Observations: {len(rainfall_data)}")
            print(
                "Geographic locations: "
                f"{rainfall_data['georef_department_id'].nunique()}"
            )
            print(
                "Downloaded files: "
                f"{download_report['downloaded_count']}"
            )
            print(
                "Reused files: "
                f"{download_report['skipped_count']}"
            )
            print(
                "Failed downloads: "
                f"{download_report['failed_count']}"
            )
            print(f"Dataset: {rainfall_data_path}")
            print(f"Quality report: {rainfall_report_path}")

    if args.calendars:

        print("\nRunning calendar pipelines...")

        calendar_periods = (
            (
                "historical",
                args.historical_start_year,
                args.historical_end_year,
            ),
            (
                "study",
                args.study_start_year,
                args.study_end_year,
            ),
        )

        generated_calendars = {}

        for calendar_type, start_year, end_year in calendar_periods:

            calendar_data, calendar_checks = run_calendar_pipeline(
                reference_path=args.calendar_reference_path,
                start_year=start_year,
                end_year=end_year,
            )

            generated_calendars[calendar_type] = calendar_data

            calendar_data_path, calendar_report_path = (
                export_calendar_data(
                    calendar_data=calendar_data,
                    quality_report=calendar_checks,
                    output_dir=args.output_dir,
                    calendar_type=calendar_type,
                )
            )

            print(f"\n{calendar_type.capitalize()} calendars completed.")
            print(f"Records: {len(calendar_data)}")
            print(
                "Campaigns: "
                f"{calendar_checks['unique_campaigns']}"
            )
            print(
                "ORA zones: "
                f"{calendar_checks['unique_ora_zones']}"
            )
            print(f"Dataset: {calendar_data_path}")
            print(f"Quality report: {calendar_report_path}")

    if args.database:

        print("\nBuilding integrated SQLite database...")

        try:
            table_counts = build_database(
                database_path=args.database_path,
                interim_dir=args.output_dir,
                geographic_path=args.geographic_path,
                region_mapping_path=args.region_mapping_path,
                overwrite=args.overwrite_database,
            )

        except (OSError, ValueError) as error:
            parser.exit(
                status=1,
                message=f"Database generation failed: {error}\n",
            )

        print("Database generation completed.")

        for table_name, record_count in table_counts.items():
            print(f"{table_name}: {record_count:,}")

        print(f"Total records: {sum(table_counts.values()):,}")
        print(f"Database: {args.database_path}")



if __name__ == "__main__":
    main()
