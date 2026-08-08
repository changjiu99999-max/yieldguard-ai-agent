from pathlib import Path


def test_seed_sql_guards_required_lot_counts() -> None:
    seed_path = Path(__file__).parents[1] / "database" / "init" / "002_seed_data.sql"
    seed_sql = seed_path.read_text(encoding="utf-8")

    assert "generate_series(1, 1000)" in seed_sql
    assert "lot_count <> 1000" in seed_sql
    assert "anomaly_count <> 100" in seed_sql
    assert "machine_drift" in seed_sql
    assert "material_issue" in seed_sql
    assert "process_parameter_shift" in seed_sql
