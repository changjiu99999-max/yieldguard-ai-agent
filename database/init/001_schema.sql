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
    good_units INTEGER NOT NULL CHECK (good_units >= 0 AND good_units <= total_units),
    anomaly_type VARCHAR(64),
    CONSTRAINT lot_anomaly_type_check CHECK (
        anomaly_type IS NULL OR anomaly_type IN (
            'machine_drift', 'material_issue', 'process_parameter_shift'
        )
    )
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

CREATE TABLE process_event (
    id BIGSERIAL PRIMARY KEY,
    lot_id VARCHAR(32) NOT NULL REFERENCES lot(id),
    station_id BIGINT NOT NULL REFERENCES station(id),
    machine_id BIGINT NOT NULL REFERENCES machine(id),
    event_time TIMESTAMPTZ NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    parameters JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_anomaly BOOLEAN NOT NULL DEFAULT FALSE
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
CREATE INDEX idx_lot_anomaly_type ON lot(anomaly_type);
CREATE INDEX idx_machine_station ON machine(station_id);
CREATE INDEX idx_process_event_lot_time ON process_event(lot_id, event_time);
CREATE INDEX idx_process_event_anomaly ON process_event(lot_id) WHERE is_anomaly;
CREATE INDEX idx_process_event_parameters ON process_event USING GIN(parameters);
CREATE INDEX idx_defect_lot ON defect(lot_id);
CREATE INDEX idx_defect_type ON defect(defect_type);

COMMIT;
