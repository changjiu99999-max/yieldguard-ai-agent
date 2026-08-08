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

INSERT INTO material_lot (
    id, material_code, supplier_code, received_at,
    incoming_quality_score, moisture_pct
)
SELECT
    'ML-' || LPAD(n::text, 6, '0'),
    CASE
        WHEN n <= 40 OR n > 120 THEN 'SOLDER-PASTE-X'
        WHEN n <= 80 THEN 'BARE-BOARD-A'
        ELSE 'COMPONENT-KIT-B'
    END,
    'SUP-' || LPAD((((n - 1) % 5) + 1)::text, 2, '0'),
    CASE
        WHEN n > 120
            THEN '2026-01-18T00:00:00Z'::timestamptz + (n - 121) * INTERVAL '30 minutes'
        ELSE '2025-11-01T00:00:00Z'::timestamptz + n * INTERVAL '6 hours'
    END,
    CASE
        WHEN n BETWEEN 36 AND 40 THEN 70 + (n % 7)
        WHEN n > 120 THEN 90 + (n % 5)
        ELSE 96 + (n % 4)
    END,
    CASE
        WHEN n BETWEEN 36 AND 40 THEN 0.24 + (n % 5) * 0.01
        WHEN n > 120 THEN 0.08 + (n % 3) * 0.01
        ELSE 0.04 + (n % 4) * 0.01
    END
FROM generate_series(1, 140) AS n;

WITH lot_context AS (
    SELECT l.id, SUBSTRING(l.id FROM 5)::integer AS lot_number
    FROM lot l
), usage_seed AS (
    SELECT
        id AS lot_id,
        CASE
            WHEN lot_number BETWEEN 851 AND 870 THEN 121 + (lot_number - 851)
            WHEN lot_number > 900 AND lot_number % 3 = 2 THEN 36 + (lot_number % 5)
            ELSE 1 + ((lot_number - 1) % 35)
        END AS material_number,
        'solder_paste' AS usage_role
    FROM lot_context
    UNION ALL
    SELECT id, 41 + ((lot_number - 1) % 40), 'bare_board'
    FROM lot_context
    UNION ALL
    SELECT id, 81 + ((lot_number - 1) % 40), 'component_set'
    FROM lot_context
)
INSERT INTO lot_material_usage (lot_id, material_lot_id, usage_role)
SELECT
    lot_id,
    'ML-' || LPAD(material_number::text, 6, '0'),
    usage_role
FROM usage_seed;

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

WITH lot_context AS (
    SELECT
        l.*,
        SUBSTRING(l.id FROM 5)::integer AS lot_number
    FROM lot l
), measurements AS (
    SELECT
        l.id AS lot_id,
        s.id AS station_id,
        m.id AS machine_id,
        CASE s.code
            WHEN 'SMT' THEN 'solder_paste_inspection'
            WHEN 'REFLOW' THEN 'thermal_profile'
            WHEN 'AOI' THEN 'optical_inspection'
            ELSE 'functional_test'
        END AS inspection_type,
        CASE
            WHEN s.code = 'SMT' THEN 'paste_deposit_height_um'
            WHEN s.code = 'REFLOW' THEN 'peak_temperature_c'
            WHEN s.code = 'AOI' AND l.lot_number BETWEEN 871 AND 900
                THEN 'solder_joint_acceptance_pct'
            WHEN s.code = 'AOI' THEN 'false_call_rate_pct'
            ELSE 'functional_pass_rate_pct'
        END AS metric_name,
        CASE
            WHEN s.code = 'SMT' AND l.lot_number > 900 AND l.lot_number % 3 = 2 THEN 70
            WHEN s.code = 'SMT' THEN 100
            WHEN s.code = 'REFLOW' AND l.lot_number > 900 AND l.lot_number % 3 = 0 THEN 268
            WHEN s.code = 'REFLOW' THEN 245
            WHEN s.code = 'AOI' AND l.lot_number BETWEEN 871 AND 900 THEN 88
            WHEN s.code = 'AOI' AND l.lot_number > 900 AND l.lot_number % 3 = 1 THEN 8.4
            WHEN s.code = 'AOI' THEN 1.1
            ELSE ROUND((l.good_units::numeric / l.total_units) * 100, 2)
        END::double precision AS numeric_value,
        CASE
            WHEN s.code = 'SMT' THEN 80
            WHEN s.code = 'REFLOW' THEN 235
            WHEN s.code = 'AOI' AND l.lot_number BETWEEN 871 AND 900 THEN 95
            WHEN s.code = 'AOI' THEN 0
            ELSE 95
        END::double precision AS lower_spec,
        CASE
            WHEN s.code = 'SMT' THEN 120
            WHEN s.code = 'REFLOW' THEN 250
            WHEN s.code = 'AOI' AND l.lot_number BETWEEN 871 AND 900 THEN 100
            WHEN s.code = 'AOI' THEN 3
            ELSE 100
        END::double precision AS upper_spec,
        l.started_at + s.sequence * INTERVAL '5 minutes' + INTERVAL '30 seconds'
            AS inspected_at
    FROM lot_context l
    CROSS JOIN station s
    JOIN machine m ON m.code = CASE
        WHEN l.lot_number > 900 AND l.lot_number % 3 = 1 AND s.code = 'AOI' THEN 'AOI-02'
        ELSE s.code || '-' || LPAD((((l.lot_number + s.sequence) % 2) + 1)::text, 2, '0')
    END
    WHERE l.lot_number NOT BETWEEN 851 AND 870 OR s.code = 'TEST'
)
INSERT INTO inspection_result (
    lot_id, station_id, machine_id, inspection_type, metric_name,
    numeric_value, lower_spec, upper_spec, result, inspected_at
)
SELECT
    lot_id,
    station_id,
    machine_id,
    inspection_type,
    metric_name,
    numeric_value,
    lower_spec,
    upper_spec,
    CASE
        WHEN numeric_value BETWEEN lower_spec AND upper_spec THEN 'pass'
        ELSE 'fail'
    END,
    inspected_at
FROM measurements;

DO $$
DECLARE
    lot_count INTEGER;
    low_yield_count INTEGER;
    threshold_violation_count INTEGER;
    material_lot_count INTEGER;
    material_usage_count INTEGER;
    inspection_count INTEGER;
    failed_inspection_count INTEGER;
    sparse_inspection_lot_count INTEGER;
    singleton_material_lot_count INTEGER;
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
    SELECT COUNT(*) INTO material_lot_count FROM material_lot;
    SELECT COUNT(*) INTO material_usage_count FROM lot_material_usage;
    SELECT COUNT(*) INTO inspection_count FROM inspection_result;
    SELECT COUNT(*) INTO failed_inspection_count FROM inspection_result WHERE result = 'fail';
    SELECT COUNT(*) INTO sparse_inspection_lot_count
    FROM (
        SELECT l.id
        FROM lot l
        LEFT JOIN inspection_result i ON i.lot_id = l.id
        GROUP BY l.id
        HAVING COUNT(i.id) < 2
    ) sparse_lots;
    SELECT COUNT(*) INTO singleton_material_lot_count
    FROM (
        SELECT m.id
        FROM material_lot m
        JOIN lot_material_usage u ON u.material_lot_id = m.id
        GROUP BY m.id
        HAVING COUNT(*) = 1
    ) singleton_material_lots;

    IF lot_count <> 1000
        OR low_yield_count <> 100
        OR threshold_violation_count <> 100
        OR material_lot_count <> 140
        OR material_usage_count <> 3000
        OR inspection_count <> 3940
        OR failed_inspection_count <> 230
        OR sparse_inspection_lot_count <> 20
        OR singleton_material_lot_count <> 20 THEN
        RAISE EXCEPTION 'Invalid seed counts: lots=%, low_yield=%, threshold_violations=%, material_lots=%, usages=%, inspections=%, failed_inspections=%, sparse_lots=%, singleton_materials=%',
            lot_count, low_yield_count, threshold_violation_count,
            material_lot_count, material_usage_count, inspection_count,
            failed_inspection_count, sparse_inspection_lot_count,
            singleton_material_lot_count;
    END IF;
END $$;

COMMIT;
