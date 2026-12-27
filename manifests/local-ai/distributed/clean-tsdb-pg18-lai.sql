-- Clean Up Schema & Extensions
DROP TABLE items CASCADE;
DROP TABLE prompt_embeddings CASCADE;
DROP TABLE model_vectors CASCADE;
DROP EXTENSION vector CASCADE;
DROP EXTENSION vectorscale CASCADE;
DROP EXTENSION pg_textsearch CASCADE;
DROP EXTENSION timescaledb CASCADE;
DROP SCHEMA extensions CASCADE;
-- Check for available extensions
SELECT extname, extversion
FROM pg_extension
WHERE extname IN ('vector', 'vectorscale', 'pg_textsearch', 'timescaledb');
-- Check for extensions installed version
SELECT name, default_version, installed_version
FROM pg_available_extensions
WHERE name IN ('vector', 'vectorscale', 'pg_textsearch', 'timescaledb');