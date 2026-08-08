# Manufacturing data contract

## Identifiers and units

- Lot IDs use `LOT-NNNNNN`.
- Timestamps are stored as `TIMESTAMPTZ` and synthetic seed values are UTC.
- Yield is calculated as `good_units / total_units * 100` and reported as a percent.
- Temperatures are Celsius, speeds are metres/minute, and offsets are millimetres.

## Core entities

- `product`: manufactured SKU identity.
- `lot`: production quantity, good quantity, and material batch.
- `station`: ordered process step.
- `machine`: equipment assigned to a station.
- `process_event`: time-stamped raw JSONB process parameters.
- `defect`: aggregated defect observation, severity, source equipment, and confidence.

## Observable engineering signatures

- AOI: calibration offset must remain from -0.10 to 0.10 mm; false-call rate <= 3%.
- SMT: material moisture <= 0.15%; feeder alarm count must be zero.
- Reflow: peak temperature 235-250 C; conveyor speed 0.80-0.90 m/min.
- Test: pass rate >= 95%.

The business schema stores no target or precomputed abnormality columns. The Tool
derives parameter findings at query time from these limits, and the Agent treats the
result as evidence for a candidate rather than proof of causation. Hidden synthetic
targets exist only behind the evaluation boundary.
