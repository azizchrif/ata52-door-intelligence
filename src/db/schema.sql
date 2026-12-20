DROP TABLE IF EXISTS door_reports;

CREATE TABLE door_reports (
    id               SERIAL PRIMARY KEY,
    control_number   TEXT,
    difficulty_date  DATE,
    year             INTEGER NOT NULL,
    jasc_code        TEXT NOT NULL,
    operator         TEXT,
    aircraft_make    TEXT,
    aircraft_model   TEXT,
    make_clean       TEXT,
    model_family     TEXT,
    discrepancy      TEXT
);

CREATE INDEX idx_door_reports_jasc ON door_reports (jasc_code);
CREATE INDEX idx_door_reports_family ON door_reports (model_family);