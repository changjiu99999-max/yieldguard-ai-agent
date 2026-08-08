# Manufacturing data contract

## Identifiers and units

- Lot IDs use `LOT-NNNNNN`.
- Timestamps are stored as `TIMESTAMPTZ` and synthetic seed values are UTC.
- Yield is calculated as `good_units / total_units * 100` and reported as a percent.
- Temperatures are Celsius, speeds are metres/minute, and offsets are millimetres.

## Core entities

- `product`: manufactured SKU identity.
- `lot`: production quantity, good quantity, material batch, and known synthetic label.
- `station`: ordered process step.
- `machine`: equipment assigned to a station.
- `process_event`: time-stamped JSONB process parameters and an anomaly flag.
- `defect`: aggregated defect observation, severity, source equipment, and confidence.

## Synthetic anomaly signatures

- `machine_drift`: anomalous AOI calibration offset on `AOI-02`.
- `material_issue`: high material moisture and feeder alarms at SMT.
- `process_parameter_shift`: reflow peak temperature and conveyor-speed shift.

`anomaly_type` is ground truth for synthetic evaluation only. A production system must
not expose a label as evidence or assume correlation establishes causation.
