from models.quality import LotAnalysis


def test_lot_analysis_serializes_business_field_names(anomalous_lot_analysis) -> None:
    payload = anomalous_lot_analysis.model_dump(by_alias=True)

    assert payload["yield"] == 92.38
    assert payload["defect"][0]["defect_type"] == "inspection_false_reject"
    assert payload["station"] == ["SMT", "REFLOW", "AOI", "TEST"]
    assert payload["machine"][2] == "AOI-02"
    assert "anomaly_type" not in payload
    assert "is_anomaly" not in payload["process evidence"][0]
    assert payload["material_batch"] == "MAT-021"
    assert payload["process evidence"][0]["parameter_findings"][0]["status"] == "out_of_limit"


def test_lot_analysis_is_typed(anomalous_lot_analysis) -> None:
    assert isinstance(anomalous_lot_analysis, LotAnalysis)
