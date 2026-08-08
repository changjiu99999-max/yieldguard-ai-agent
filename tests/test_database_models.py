from models.database import Base


def test_quality_intelligence_model_columns() -> None:
    expected_columns = {
        "material_lot": {
            "id",
            "material_code",
            "supplier_code",
            "received_at",
            "incoming_quality_score",
            "moisture_pct",
        },
        "lot_material_usage": {"lot_id", "material_lot_id", "usage_role"},
        "inspection_result": {
            "id",
            "lot_id",
            "station_id",
            "machine_id",
            "inspection_type",
            "metric_name",
            "numeric_value",
            "lower_spec",
            "upper_spec",
            "result",
            "inspected_at",
        },
    }

    for table_name, columns in expected_columns.items():
        assert columns <= set(Base.metadata.tables[table_name].columns.keys())


def test_business_models_contain_no_ground_truth_columns() -> None:
    forbidden_columns = {
        "anomaly_type",
        "ground_truth",
        "is_abnormal",
        "root_cause",
        "expected_root_cause",
        "is_anomaly",
        "scenario_type",
    }

    for table in Base.metadata.tables.values():
        assert forbidden_columns.isdisjoint(table.columns.keys()), table.name


def test_legacy_material_batch_is_preserved() -> None:
    assert "material_batch" in Base.metadata.tables["lot"].columns
