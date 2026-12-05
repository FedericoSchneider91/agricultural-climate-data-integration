import json

import pandas as pd

from agro_data.export import export_agricultural_data


def test_export_agricultural_data(tmp_path):
    cleaned_data = pd.DataFrame({
        "departamento_id": ["06623", "06623"],
        "campania": ["2010/2011", "2011/2012"],
        "produccion_tm": [15000, 18000],
    })

    quality_checks = {
        "total_observations": 2,
        "duplicate_keys": 0,
        "missing_keys": 0,
    }

    output_dir = tmp_path / "interim"

    data_path, report_path = export_agricultural_data(
        cleaned_data,
        quality_checks,
        output_dir,
    )

    assert data_path.exists()
    assert report_path.exists()

    assert data_path.name == "agricultural_clean.csv"
    assert report_path.name == "agricultural_quality_report.json"

    exported_data = pd.read_csv(
        data_path,
        dtype={"departamento_id": str},
    )

    pd.testing.assert_frame_equal(
        exported_data,
        cleaned_data,
    )

    with report_path.open("r", encoding="utf-8") as file:
        exported_report = json.load(file)

    assert exported_report == quality_checks