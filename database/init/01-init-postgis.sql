-- Bootstrap script executed automatically by the postgis Docker image
-- on first start. Enables required extensions in the application DB.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Optional: an analytics schema to keep operational + analytical tables separated
CREATE SCHEMA IF NOT EXISTS analytics;

-- Verify
DO $$
BEGIN
    RAISE NOTICE 'PostGIS version: %', PostGIS_full_version();
END $$;
