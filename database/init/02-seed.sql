-- Optional seed data inserted on initial DB bootstrap.
-- These rows are useful for local development sanity checks.
-- The actual tables are created by the application via SQLAlchemy/Alembic;
-- if they do not exist yet, these inserts will be skipped gracefully.

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables
               WHERE table_name = 'telemetry_streams') THEN
        INSERT INTO telemetry_streams (id, name, domain, topic, schema_version, status, description)
        VALUES
            (uuid_generate_v4(), 'satellite-default', 'satellite',
             'geo.satellite.telemetry', 'v1', 'active', 'Default satellite telemetry stream'),
            (uuid_generate_v4(), 'aircraft-default', 'aircraft',
             'geo.aircraft.telemetry', 'v1', 'active', 'Default aircraft telemetry stream'),
            (uuid_generate_v4(), 'weather-default', 'weather',
             'geo.weather.observations', 'v1', 'active', 'Default weather observations stream')
        ON CONFLICT (name) DO NOTHING;
    END IF;
END $$;
