"""Integration tests for agricultural data pipelines."""

from agro_data.pipeline import run_agricultural_pipeline


def test_run_agricultural_pipeline(tmp_path):
    """Verify the complete agricultural processing workflow."""

    raw_path = tmp_path / "agricultural_sample.csv"

    raw_path.write_text(
        "cultivo,anio,campania,provincia,provincia_id,"
        "departamento,departamento_id,"
        "superficie_sembrada_ha,superficie_cosechada_ha,"
        "produccion_tm,rendimiento_kgxha\n"
        "soja 1ra,2010,2010/2011,Buenos Aires,06,"
        "Pergamino,06623,100,90,270,3000\n"
        "soja 1ra,2011,2011/2012,Buenos Aires,06,"
        "Pergamino,06623,120,110,330,3000\n"
        "maiz,2010,2010/2011,Buenos Aires,06,"
        "Pergamino,06623,100,100,800,8000\n"
        "soja 1ra,2010,2010/2011,Cordoba,14,"
        "Marcos Juarez,14084,100,100,300,3000\n"
        "soja 1ra,2020,2020/2021,Buenos Aires,06,"
        "Pergamino,06623,100,100,300,3000\n",
        encoding="utf-8",
    )

    cleaned_data, checks = run_agricultural_pipeline(
        raw_path=raw_path,
        province_id="06",
        crop="soja 1ra",
        start_year=2010,
        end_year=2019,
    )

    assert len(cleaned_data) == 2

    assert cleaned_data["provincia_id"].eq("06").all()
    assert cleaned_data["cultivo"].eq("soja 1ra").all()
    assert cleaned_data["departamento_id"].eq("06623").all()

    assert checks["total_observations"] == 2
    assert checks["unique_departments"] == 1
    assert checks["missing_keys"] == 0
    assert checks["duplicate_keys"] == 0
    assert checks["invalid_department_ids"] == 0
    assert checks["missing_numeric_values"] == 0
    assert checks["negative_numeric_values"] == 0
    assert checks["harvested_exceeds_planted"] == 0