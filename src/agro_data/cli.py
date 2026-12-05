"""Command-line interface for the agricultural data pipeline."""

import argparse
from pathlib import Path

from agro_data.pipeline import run_agricultural_pipeline
from agro_data.export import export_agricultural_data


def main() -> None:
    """Run the agricultural pipeline from the command line."""

    parser = argparse.ArgumentParser(
        description="Process and validate agricultural data."
    )

    parser.add_argument(
        "--raw-path",
        type=Path,
        default=Path(
            "data/raw/estimaciones-agricolas-2026-03.csv"
        ),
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

    args = parser.parse_args()

    if args.start_year > args.end_year:
        parser.error("Start year cannot exceed end year.")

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


if __name__ == "__main__":
    main()
    