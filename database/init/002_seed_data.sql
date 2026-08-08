BEGIN;

INSERT INTO product (sku, name, description, created_at) VALUES
    ('PCB-CTRL-A', 'Control Board A', 'Synthetic controller PCB', '2026-01-01T00:00:00Z'),
    ('PCB-POWER-B', 'Power Board B', 'Synthetic power PCB', '2026-01-01T00:00:00Z'),
    ('PCB-SENSOR-C', 'Sensor Board C', 'Synthetic sensor PCB', '2026-01-01T00:00:00Z');

INSERT INTO station (code, name, sequence) VALUES
    ('SMT', 'Surface Mount', 1),
    ('REFLOW', 'Reflow Oven', 2),
    ('AOI', 'Automated Optical Inspection', 3),
    ('TEST', 'Functional Test', 4);

INSERT INTO machine (code, station_id, model, status)
SELECT machine_code, s.id, machine_model, 'active'
FROM (
    VALUES
        ('SMT-01', 'SMT', 'PickPlace-X1'),
        ('SMT-02', 'SMT', 'PickPlace-X1'),
        ('REFLOW-01', 'REFLOW', 'Oven-R8'),
        ('REFLOW-02', 'REFLOW', 'Oven-R8'),
        ('AOI-01', 'AOI', 'Vision-V5'),
        ('AOI-02', 'AOI', 'Vision-V5'),
        ('TEST-01', 'TEST', 'ICT-T3'),
        ('TEST-02', 'TEST', 'ICT-T3')
) AS seed(machine_code, station_code, machine_model)
JOIN station s ON s.code = seed.station_code;

WITH generated AS (
    SELECT
        n,
        'LOT-' || LPAD(n::text, 6, '0') AS lot_id,
        1000 + (n % 5) * 50 AS total_units
    FROM generate_series(1, 1000) AS n
)
INSERT INTO lot (
    id, product_id, material_batch, started_at, completed_at,
    total_units, good_units
)
SELECT
    generated.lot_id,
    ((generated.n - 1) % 3) + 1,
    'MAT-' || LPAD((generated.n % 40)::text, 3, '0'),
    '2026-01-01T00:00:00Z'::timestamptz + generated.n * INTERVAL '30 minutes',
    '2026-01-01T00:00:00Z'::timestamptz + generated.n * INTERVAL '30 minutes' + INTERVAL '22 minutes',
    generated.total_units,
    generated.total_units - CASE
        WHEN generated.n > 900 AND generated.n % 3 = 1 THEN 72 + (generated.n % 19)
        WHEN generated.n > 900 AND generated.n % 3 = 2 THEN 96 + (generated.n % 23)
        WHEN generated.n > 900 AND generated.n % 3 = 0 THEN 118 + (generated.n % 29)
        ELSE 2 + (generated.n % 7)
    END
FROM generated;

WITH lot_context AS (
    SELECT
        l.*,
        SUBSTRING(l.id FROM 5)::integer AS lot_number
    FROM lot l
)
INSERT INTO process_event (
    lot_id, station_id, machine_id, event_time, event_type, parameters
)
SELECT
    l.id,
    s.id,
    m.id,
    l.started_at + s.sequence * INTERVAL '5 minutes',
    'process_completed',
    CASE s.code
        WHEN 'SMT' THEN jsonb_build_object(
            'placement_accuracy_mm', 0.03,
            'material_moisture_pct',
                CASE WHEN l.lot_number > 900 AND l.lot_number % 3 = 2 THEN 0.31 ELSE 0.06 END,
            'feeder_alarm_count',
                CASE WHEN l.lot_number > 900 AND l.lot_number % 3 = 2 THEN 4 ELSE 0 END
        )
        WHEN 'REFLOW' THEN jsonb_build_object(
            'peak_temperature_c',
                CASE WHEN l.lot_number > 900 AND l.lot_number % 3 = 0 THEN 268 ELSE 245 END,
            'conveyor_speed_m_min',
                CASE WHEN l.lot_number > 900 AND l.lot_number % 3 = 0 THEN 0.71 ELSE 0.85 END
        )
        WHEN 'AOI' THEN jsonb_build_object(
            'calibration_offset_mm',
                CASE WHEN l.lot_number > 900 AND l.lot_number % 3 = 1 THEN 0.36 ELSE 0.02 END,
            'false_call_rate_pct',
                CASE WHEN l.lot_number > 900 AND l.lot_number % 3 = 1 THEN 8.4 ELSE 1.1 END
        )
        ELSE jsonb_build_object('pass_rate_pct', ROUND((l.good_units::numeric / l.total_units) * 100, 2))
    END
FROM lot_context l
CROSS JOIN station s
JOIN machine m ON m.code = CASE
    WHEN l.lot_number > 900 AND l.lot_number % 3 = 1 AND s.code = 'AOI' THEN 'AOI-02'
    ELSE s.code || '-' || LPAD((((SUBSTRING(l.id FROM 5)::integer + s.sequence) % 2) + 1)::text, 2, '0')
END;

WITH lot_context AS (
    SELECT
        l.*,
        SUBSTRING(l.id FROM 5)::integer AS lot_number
    FROM lot l
)
INSERT INTO defect (
    lot_id, station_id, machine_id, defect_type, quantity,
    severity, detected_at, metadata, confidence
)
SELECT
    l.id,
    s.id,
    m.id,
    CASE
        WHEN l.lot_number > 900 AND l.lot_number % 3 = 1 THEN 'inspection_false_reject'
        WHEN l.lot_number > 900 AND l.lot_number % 3 = 2 THEN 'insufficient_solder'
        WHEN l.lot_number > 900 AND l.lot_number % 3 = 0 THEN 'component_tombstone'
        ELSE 'minor_cosmetic'
    END,
    l.total_units - l.good_units,
    CASE WHEN l.lot_number <= 900 THEN 'low' ELSE 'high' END,
    l.completed_at,
    jsonb_build_object('synthetic', true, 'observation_source', 'simulator'),
    CASE WHEN l.lot_number <= 900 THEN 0.82 ELSE 0.96 END
FROM lot_context l
JOIN station s ON s.code = CASE
    WHEN l.lot_number > 900 AND l.lot_number % 3 = 2 THEN 'SMT'
    WHEN l.lot_number > 900 AND l.lot_number % 3 = 0 THEN 'REFLOW'
    ELSE 'AOI'
END
JOIN machine m ON m.code = CASE
    WHEN l.lot_number > 900 AND l.lot_number % 3 = 1 THEN 'AOI-02'
    WHEN l.lot_number > 900 AND l.lot_number % 3 = 2 THEN 'SMT-02'
    WHEN l.lot_number > 900 AND l.lot_number % 3 = 0 THEN 'REFLOW-02'
    ELSE 'AOI-01'
END;

DO $$
DECLARE
    lot_count INTEGER;
    low_yield_count INTEGER;
    threshold_violation_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO lot_count FROM lot;
    SELECT COUNT(*) INTO low_yield_count
    FROM lot
    WHERE good_units::numeric / total_units < 0.95;
    SELECT COUNT(DISTINCT lot_id) INTO threshold_violation_count
    FROM process_event
    WHERE
        (parameters ? 'calibration_offset_mm'
            AND (parameters->>'calibration_offset_mm')::numeric > 0.10)
        OR (parameters ? 'material_moisture_pct'
            AND (parameters->>'material_moisture_pct')::numeric > 0.15)
        OR (parameters ? 'peak_temperature_c'
            AND (parameters->>'peak_temperature_c')::numeric > 250);

    IF lot_count <> 1000 OR low_yield_count <> 100 OR threshold_violation_count <> 100 THEN
        RAISE EXCEPTION 'Invalid seed counts: lots=%, low_yield=%, threshold_violations=%',
            lot_count, low_yield_count, threshold_violation_count;
    END IF;
END $$;

COMMIT;
