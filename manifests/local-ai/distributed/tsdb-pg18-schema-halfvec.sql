-- Select user to run query
SET ROLE localai;
SELECT current_user;
GRANT ALL PRIVILEGES ON DATABASE localai TO localai;
-- Allow creating and accessing objects in the schema
GRANT ALL ON SCHEMA public TO localai;
-- Grant access to all existing tables and sequences
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO localai;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO localai;
-- Ensure future tables and sequences created by the current admin user are also accessible
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO localai;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO localai;
-- Create schema extensions
CREATE SCHEMA IF NOT EXISTS extensions;
GRANT USAGE ON SCHEMA extensions TO PUBLIC;
-- Enable extensions on slected schema
CREATE EXTENSION IF NOT EXISTS pg_textsearch SCHEMA extensions CASCADE;
CREATE EXTENSION IF NOT EXISTS timescaledb SCHEMA extensions CASCADE;
-- Remove vectorscale due to CPU not support AVX2
-- CREATE EXTENSION IF NOT EXISTS vectorscale SCHEMA extensions CASCADE;
CREATE EXTENSION IF NOT EXISTS vector SCHEMA extensions CASCADE;
ALTER DATABASE localai SET search_path TO public, extensions;
-- Create models table for halfvec embeddings
CREATE TABLE IF NOT EXISTS model_halfvecs (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding extensions.halfvec(1536),
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
ALTER TABLE model_halfvecs ADD COLUMN embedding extensions.halfvec(1536);
-- Create index for fast halfvec similarity search
CREATE INDEX ON model_halfvecs USING hnsw (embedding halfvec_cosine_ops);
-- Create embeddings table for prompt embeddings
CREATE TABLE IF NOT EXISTS prompt_embeddings (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding extensions.halfvec(1536),
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);
ALTER TABLE prompt_embeddings ADD COLUMN embedding extensions.halfvec(1536);
-- Create index for prompt embeddings & fix memory issue
CREATE INDEX ON prompt_embeddings USING hnsw (embedding halfvec_cosine_ops);
SET maintenance_work_mem = '1GB';
SET max_parallel_maintenance_workers = 3;
CREATE TABLE IF NOT EXISTS items (
    id bigserial PRIMARY KEY,
    embedding extensions.halfvec(1536)
);
ALTER TABLE items ADD COLUMN embedding extensions.halfvec(1536);
CREATE INDEX items_hnsw ON items USING hnsw (embedding halfvec_cosine_ops);

-- Create a TimescaleDB hypertable with a vector column
CREATE TABLE documents (
 id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
 created_at TIMESTAMPTZ,
 author_id BIGINT,
 content TEXT,
 embedding halfvec(1536)
);
CREATE INDEX CONCURRENTLY ON documents
USING hnsw (embedding halfvec_cosine_ops);

-- Add hybrid search
CREATE TABLE documents (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  content TEXT NOT NULL,
  embedding halfvec(1536) NOT NULL
);

-- BM25 index for keyword search
CREATE INDEX ON documents USING bm25 (content) WITH (text_config = 'english');

-- HNSW index for semantic search
CREATE INDEX ON documents USING hnsw (embedding halfvec_cosine_ops);

-- Recommended postgres settings
ALTER SYSTEM SET shared_preload_libraries = '"pg_textsearch, timescaledb"';
ALTER SYSTEM SET timescaledb.max_background_workers = '16';
ALTER SYSTEM SET max_worker_processes = '32';

-- Check for available extensions
SELECT extname, extversion
FROM pg_extension
WHERE extname IN ('vector', 'vectorscale', 'pg_textsearch', 'timescaledb');
-- Check for extensions installed version
SELECT name, default_version, installed_version
FROM pg_available_extensions
WHERE name IN ('vector', 'vectorscale', 'pg_textsearch', 'timescaledb');