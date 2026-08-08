"""Shared test fixtures."""

import pytest

from models.quality import DefectSummary, LotAnalysis, ProcessEvidence


@pytest.fixture
def anomalous_lot_analysis() -> LotAnalysis:
    return LotAnalysis(
        lot_id="LOT-000901",
        product_sku="PCB-CTRL-A",
        anomaly_type="machine_drift",
        yield_percent=92.38,
        defects=[
            DefectSummary(
                defect_type="inspection_false_reject",
                quantity=80,
                severity="high",
                station="AOI",
                machine="AOI-02",
            )
        ],
        stations=["SMT", "REFLOW", "AOI", "TEST"],
        machines=["SMT-01", "REFLOW-02", "AOI-02", "TEST-02"],
        process_evidence=[
            ProcessEvidence(
                station="AOI",
                machine="AOI-02",
                event_type="process_completed",
                is_anomaly=True,
                parameters={"calibration_offset_mm": 0.36},
            )
        ],
    )
