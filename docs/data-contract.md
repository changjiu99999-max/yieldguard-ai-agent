# Manufacturing data contract

## Identifiers and units

- Lot IDs use `LOT-NNNNNN`.
- Timestamps are stored as `TIMESTAMPTZ` and synthetic seed values are UTC.
- Yield is calculated as `good_units / total_units * 100` and reported as a percent.
- Temperatures are Celsius, speeds are metres/minute, and offsets are millimetres.
- Incoming quality scores use a 0-100 scale; higher values indicate stronger incoming results.
- Moisture values use percentage points as recorded by incoming inspection equipment.

## Core entities

- `product`: manufactured SKU identity.
- `lot`: production quantity, good quantity, and material batch.
- `station`: ordered process step.
- `machine`: equipment assigned to a station.
- `process_event`: time-stamped raw JSONB process parameters.
- `defect`: aggregated defect observation, severity, source equipment, and confidence.
- `material_lot`: received supplier material with observable incoming quality measurements.
- `lot_material_usage`: many-to-many traceability between production lots and consumed material lots.
- `inspection_result`: numeric station inspection, specification window, and observed disposition.

## Material traceability

Each production lot references material through `lot_material_usage`. `usage_role`
identifies how the material was consumed, currently `solder_paste`, `bare_board`, or
`component_set`. A material lot can be consumed by many production lots, which enables
future history-based analysis without encoding a conclusion in the business data.

`lot.material_batch` remains required for the v0.1.0 API and Tool contract. It is a
legacy compatibility field and is not removed or reinterpreted in Work Package A.

## Inspection observations

Each `inspection_result` belongs to one production lot, station, and machine. Its
`numeric_value` is compared with `lower_spec` and `upper_spec`; `result` is the
observable inspection disposition (`pass` or `fail`). A disposition is not a root-cause
label and does not establish why a measurement fell outside specification.

Seed inspection types are solder-paste inspection, thermal-profile inspection,
optical inspection, and functional test. Sparse histories are represented by genuinely
missing earlier inspection rows rather than a special status or scenario field.

## Observable engineering signatures

- AOI: calibration offset must remain from -0.10 to 0.10 mm; false-call rate <= 3%.
- SMT: material moisture <= 0.15%; feeder alarm count must be zero.
- Reflow: peak temperature 235-250 C; conveyor speed 0.80-0.90 m/min.
- Test: pass rate >= 95%.

The business schema stores no target or precomputed abnormality columns. The Tool
derives parameter findings at query time from these limits, and the Agent treats the
result as evidence for a candidate rather than proof of causation. Hidden synthetic
targets exist only behind the evaluation boundary.

The material and inspection tables follow the same rule: they store measurements,
traceability, specification limits, and inspection outcomes only. Hidden targets remain
exclusively under `evaluation/`.

## Defect analysis contract

`GET /api/v1/lots/{lot_id}/defect-analysis` aggregates observable `defect` rows for one
production lot. It returns total defect quantity, a quantity-descending defect Pareto,
and station and machine distributions. Percentages use the lot's summed defect quantity
as their denominator. Equal quantities use stable code-based secondary ordering.

The final Pareto cumulative percentage is normalized to 100% when defects are present.
An existing lot with no positive defect quantity returns empty distributions and null
top items. Concentration fields describe where recorded defects were observed; they do
not identify a root cause.
