from pathlib import Path


def test_seed_sql_guards_required_lot_counts() -> None:
    seed_path = Path(__file__).parents[1] / "database" / "init" / "002_seed_data.sql"
    seed_sql = seed_path.read_text(encoding="utf-8")

    assert "generate_series(1, 1000)" in seed_sql
    assert "lot_count <> 1000" in seed_sql
    assert "threshold_violation_count <> 100" in seed_sql
    assert "calibration_offset_mm" in seed_sql
    assert "material_moisture_pct" in seed_sql
    assert "peak_temperature_c" in seed_sql


def test_business_schema_has_no_ground_truth_columns() -> None:
    schema_path = Path(__file__).parents[1] / "database" / "init" / "001_schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")

    assert "anomaly_type" not in schema_sql
    assert "is_anomaly" not in schema_sql
