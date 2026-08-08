BEGIN;

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE product (
    id BIGSERIAL PRIMARY KEY,
    sku VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE lot (
    id VARCHAR(32) PRIMARY KEY,
    product_id BIGINT NOT NULL REFERENCES product(id),
    material_batch VARCHAR(64) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    total_units INTEGER NOT NULL CHECK (total_units > 0),
    good_units INTEGER NOT NULL CHECK (good_units >= 0 AND good_units <= total_units)
);

CREATE TABLE material_lot (
    id VARCHAR(32) PRIMARY KEY,
    material_code VARCHAR(64) NOT NULL,
    supplier_code VARCHAR(64) NOT NULL,
    received_at TIMESTAMPTZ NOT NULL,
    incoming_quality_score DOUBLE PRECISION NOT NULL
        CHECK (incoming_quality_score >= 0 AND incoming_quality_score <= 100),
    moisture_pct DOUBLE PRECISION NOT NULL CHECK (moisture_pct >= 0)
);

CREATE TABLE lot_material_usage (
    lot_id VARCHAR(32) NOT NULL REFERENCES lot(id),
    material_lot_id VARCHAR(32) NOT NULL REFERENCES material_lot(id),
    usage_role VARCHAR(64) NOT NULL,
    PRIMARY KEY (lot_id, material_lot_id, usage_role)
);

CREATE TABLE station (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(128) NOT NULL,
    sequence INTEGER NOT NULL UNIQUE CHECK (sequence > 0)
);

CREATE TABLE machine (
    id BIGSERIAL PRIMARY KEY,
    code VARCHAR(32) NOT NULL UNIQUE,
    station_id BIGINT NOT NULL REFERENCES station(id),
    model VARCHAR(128) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'active'
);

CREATE TABLE inspection_result (
    id BIGSERIAL PRIMARY KEY,
    lot_id VARCHAR(32) NOT NULL REFERENCES lot(id),
    station_id BIGINT NOT NULL REFERENCES station(id),
    machine_id BIGINT NOT NULL REFERENCES machine(id),
    inspection_type VARCHAR(64) NOT NULL,
    metric_name VARCHAR(128) NOT NULL,
    numeric_value DOUBLE PRECISION NOT NULL,
    lower_spec DOUBLE PRECISION,
    upper_spec DOUBLE PRECISION,
    result VARCHAR(16) NOT NULL CHECK (result IN ('pass', 'fail')),
    inspected_at TIMESTAMPTZ NOT NULL,
    CHECK (lower_spec IS NULL OR upper_spec IS NULL OR lower_spec <= upper_spec)
);

CREATE TABLE process_event (
    id BIGSERIAL PRIMARY KEY,
    lot_id VARCHAR(32) NOT NULL REFERENCES lot(id),
    station_id BIGINT NOT NULL REFERENCES station(id),
    machine_id BIGINT NOT NULL REFERENCES machine(id),
    event_time TIMESTAMPTZ NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    parameters JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE defect (
    id BIGSERIAL PRIMARY KEY,
    lot_id VARCHAR(32) NOT NULL REFERENCES lot(id),
    station_id BIGINT NOT NULL REFERENCES station(id),
    machine_id BIGINT REFERENCES machine(id),
    defect_type VARCHAR(64) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    severity VARCHAR(32) NOT NULL,
    detected_at TIMESTAMPTZ NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence DOUBLE PRECISION NOT NULL CHECK (confidence >= 0 AND confidence <= 1)
);

CREATE INDEX idx_lot_product ON lot(product_id);
CREATE INDEX idx_material_lot_material_received
    ON material_lot(material_code, received_at);
CREATE INDEX idx_material_lot_supplier ON material_lot(supplier_code);
CREATE INDEX idx_lot_material_usage_material ON lot_material_usage(material_lot_id);
CREATE INDEX idx_machine_station ON machine(station_id);
CREATE INDEX idx_inspection_result_lot_time ON inspection_result(lot_id, inspected_at);
CREATE INDEX idx_inspection_result_metric ON inspection_result(metric_name);
CREATE INDEX idx_inspection_result_result ON inspection_result(result);
CREATE INDEX idx_process_event_lot_time ON process_event(lot_id, event_time);
CREATE INDEX idx_process_event_parameters ON process_event USING GIN(parameters);
CREATE INDEX idx_defect_lot ON defect(lot_id);
CREATE INDEX idx_defect_type ON defect(defect_type);

COMMIT;
