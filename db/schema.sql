-- TransitScope database schema
-- PostgreSQL 16 + PostGIS 3.5

CREATE EXTENSION IF NOT EXISTS postgis;

-- ============================================================
-- PROVENANCE
-- ============================================================

CREATE TABLE source_registry (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    local_path TEXT,
    retrieved_at TIMESTAMPTZ NOT NULL,
    sha256 TEXT NOT NULL,
    size_bytes BIGINT,
    license_note TEXT
);

-- ============================================================
-- GTFS CORE
-- ============================================================

CREATE TABLE agency (
    agency_id TEXT PRIMARY KEY,
    agency_name TEXT NOT NULL,
    agency_url TEXT,
    agency_timezone TEXT NOT NULL
);

CREATE TABLE routes (
    route_id TEXT PRIMARY KEY,
    agency_id TEXT REFERENCES agency(agency_id),
    route_short_name TEXT,
    route_long_name TEXT,
    route_type SMALLINT NOT NULL,
    route_color TEXT
);

CREATE INDEX idx_routes_agency ON routes(agency_id);

CREATE TABLE stops (
    stop_id TEXT PRIMARY KEY,
    stop_name TEXT NOT NULL,
    stop_lat DOUBLE PRECISION NOT NULL,
    stop_lon DOUBLE PRECISION NOT NULL,
    wheelchair_boarding SMALLINT DEFAULT 0
        CHECK (wheelchair_boarding IN (0, 1, 2)),
    geom GEOMETRY(Point, 4326) NOT NULL
);

CREATE INDEX idx_stops_geom ON stops USING GIST (geom);

CREATE TABLE trips (
    trip_id TEXT PRIMARY KEY,
    route_id TEXT NOT NULL REFERENCES routes(route_id),
    service_id TEXT NOT NULL,
    trip_headsign TEXT,
    direction_id SMALLINT,
    shape_id TEXT
);

CREATE INDEX idx_trips_route ON trips(route_id);
CREATE INDEX idx_trips_service ON trips(service_id);

CREATE TABLE stop_times (
    trip_id TEXT NOT NULL REFERENCES trips(trip_id),
    stop_id TEXT NOT NULL REFERENCES stops(stop_id),
    stop_sequence INT NOT NULL,
    arrival_time TEXT,
    departure_time TEXT,
    PRIMARY KEY (trip_id, stop_sequence)
);

CREATE INDEX idx_stop_times_stop ON stop_times(stop_id);

CREATE TABLE calendar (
    service_id TEXT PRIMARY KEY,
    monday SMALLINT,
    tuesday SMALLINT,
    wednesday SMALLINT,
    thursday SMALLINT,
    friday SMALLINT,
    saturday SMALLINT,
    sunday SMALLINT,
    start_date DATE,
    end_date DATE
);

CREATE TABLE calendar_dates (
    service_id TEXT NOT NULL,
    service_date DATE NOT NULL,
    exception_type SMALLINT NOT NULL
        CHECK (exception_type IN (1, 2)),
    PRIMARY KEY (service_id, service_date)
);

CREATE INDEX idx_calendar_dates_date ON calendar_dates(service_date);

CREATE TABLE shapes (
    shape_id TEXT NOT NULL,
    shape_pt_sequence INT NOT NULL,
    geom GEOMETRY(Point, 4326) NOT NULL,
    PRIMARY KEY (shape_id, shape_pt_sequence)
);

CREATE INDEX idx_shapes_geom ON shapes USING GIST (geom);

-- ============================================================
-- SPATIAL / POPULATION
-- ============================================================

CREATE TABLE ward_boundaries (
    ward_id TEXT PRIMARY KEY,
    ward_name TEXT,
    source TEXT NOT NULL,
    vintage_year INT,
    geom GEOMETRY(MultiPolygon, 4326) NOT NULL
);

CREATE INDEX idx_wards_geom ON ward_boundaries USING GIST (geom);

CREATE TABLE population_zones (
    zone_id BIGSERIAL PRIMARY KEY,
    ward_id TEXT NOT NULL REFERENCES ward_boundaries(ward_id),
    population_estimate NUMERIC NOT NULL CHECK (population_estimate >= 0),
    source TEXT NOT NULL,
    vintage_year INT NOT NULL,
    confidence TEXT NOT NULL DEFAULT 'estimated',
    geom GEOMETRY(MultiPolygon, 4326) NOT NULL
);

CREATE INDEX idx_pop_zones_geom ON population_zones USING GIST (geom);
CREATE INDEX idx_pop_zones_ward ON population_zones(ward_id);

CREATE TABLE IF NOT EXISTS feed_info (
    feed_publisher_name TEXT NOT NULL,
    feed_publisher_url TEXT NOT NULL,
    feed_lang TEXT NOT NULL,
    feed_start_date DATE,
    feed_end_date DATE,
    feed_version TEXT
);
