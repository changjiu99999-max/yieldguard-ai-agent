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
    assert "material_lot_count <> 140" in seed_sql
    assert "material_usage_count <> 3000" in seed_sql
    assert "inspection_count <> 3940" in seed_sql
    assert "failed_inspection_count <> 230" in seed_sql
    assert "sparse_inspection_lot_count <> 20" in seed_sql
    assert "singleton_material_lot_count <> 20" in seed_sql
    assert "defect_record_count <> 1400" in seed_sql
    assert "distinct_defect_type_count <> 9" in seed_sql
    assert "multi_defect_lot_count <> 100" in seed_sql
    assert "defect_quantity_mismatch_count <> 0" in seed_sql


def test_business_schema_has_no_ground_truth_columns() -> None:
    schema_path = Path(__file__).parents[1] / "database" / "init" / "001_schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")

    seed_path = Path(__file__).parents[1] / "database" / "init" / "002_seed_data.sql"
    seed_sql = seed_path.read_text(encoding="utf-8")
    forbidden_labels = {
        "anomaly_type",
        "ground_truth",
        "is_abnormal",
        "root_cause",
        "expected_root_cause",
        "is_anomaly",
        "scenario_type",
    }

    for forbidden_label in forbidden_labels:
        assert forbidden_label not in schema_sql.lower()
        assert forbidden_label not in seed_sql.lower()


def test_schema_contains_quality_intelligence_tables() -> None:
    schema_path = Path(__file__).parents[1] / "database" / "init" / "001_schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")

    assert "CREATE TABLE material_lot" in schema_sql
    assert "CREATE TABLE lot_material_usage" in schema_sql
    assert "CREATE TABLE inspection_result" in schema_sql
    assert "material_batch VARCHAR(64) NOT NULL" in schema_sql
