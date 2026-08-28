-- Pit Wall Schema
-- Clima y condiciones de pista de Formula 1, normalizado desde OpenF1 (api.openf1.org)
-- Fuente: /meetings, /sessions, /weather, /race_control

CREATE TABLE circuits (
    circuit_key         INTEGER PRIMARY KEY,
    circuit_short_name  TEXT NOT NULL,
    location            TEXT NOT NULL,
    country_name        TEXT NOT NULL,
    country_code        CHAR(3) NOT NULL,
    circuit_type         TEXT
);

CREATE TABLE meetings (
    meeting_key            INTEGER PRIMARY KEY,
    circuit_key            INTEGER NOT NULL REFERENCES circuits(circuit_key),
    meeting_name           TEXT NOT NULL,
    meeting_official_name  TEXT,
    year                   SMALLINT NOT NULL,
    date_start             TIMESTAMPTZ NOT NULL,
    date_end               TIMESTAMPTZ NOT NULL,
    gmt_offset             INTERVAL
);

CREATE TABLE sessions (
    session_key   INTEGER PRIMARY KEY,
    meeting_key   INTEGER NOT NULL REFERENCES meetings(meeting_key),
    session_type  TEXT NOT NULL,
    session_name  TEXT NOT NULL,
    date_start    TIMESTAMPTZ NOT NULL,
    date_end      TIMESTAMPTZ NOT NULL
);

CREATE TABLE weather_readings (
    id                  BIGSERIAL PRIMARY KEY,
    session_key         INTEGER NOT NULL REFERENCES sessions(session_key),
    recorded_at         TIMESTAMPTZ NOT NULL,
    air_temperature     NUMERIC(4,1),
    track_temperature   NUMERIC(4,1),
    humidity             NUMERIC(4,1),
    pressure             NUMERIC(6,1),
    wind_speed           NUMERIC(4,1),
    wind_direction        SMALLINT,
    rainfall              BOOLEAN
);
CREATE INDEX idx_weather_session_time
    ON weather_readings (session_key, recorded_at);

CREATE TABLE track_conditions (
    id             BIGSERIAL PRIMARY KEY,
    session_key    INTEGER NOT NULL REFERENCES sessions(session_key),
    recorded_at    TIMESTAMPTZ NOT NULL,
    category       TEXT NOT NULL,
    flag           TEXT,
    scope          TEXT,
    sector         SMALLINT,
    lap_number     INTEGER,
    driver_number  SMALLINT,
    message        TEXT
);
CREATE INDEX idx_track_conditions_session_time
    ON track_conditions (session_key, recorded_at);
