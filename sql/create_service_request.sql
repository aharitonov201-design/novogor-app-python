CREATE TABLE IF NOT EXISTS service_request (
    service_request_id BIGSERIAL PRIMARY KEY,
    request_number BIGINT NOT NULL UNIQUE,
    source_kind VARCHAR(64) NOT NULL,
    source_sheet VARCHAR(255) NOT NULL,
    request_type VARCHAR(64),
    system_type TEXT,
    locality TEXT,
    department TEXT,
    responsibility_zone TEXT,
    ownership TEXT,
    pipeline_year TEXT,
    address TEXT,
    manifestation TEXT,
    consequences TEXT,
    repair_group TEXT,
    diameter TEXT,
    material TEXT,
    inventory_number TEXT,
    journal_number TEXT,
    damage_type TEXT,
    applicant TEXT,
    note TEXT,
    regime_object TEXT,
    equipment_type TEXT,
    equipment_number TEXT,
    work_type TEXT,
    damage_reason TEXT,
    request_date DATE,
    closed_date DATE,
    due_date DATE,
    search_text TEXT NOT NULL DEFAULT ''
);

CREATE UNIQUE INDEX IF NOT EXISTS ix_service_request_request_number
    ON service_request (request_number);

CREATE INDEX IF NOT EXISTS ix_service_request_request_type
    ON service_request (request_type);
