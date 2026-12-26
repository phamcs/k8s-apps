SET ROLE localai;
SELECT current_user;
GRANT ALL PRIVILEGES ON DATABASE localai TO localai;
GRANT ALL ON SCHEMA public TO localai;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO localai;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO localai;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO localai;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO localai;
CREATE SCHEMA IF NOT EXISTS extensions;
GRANT USAGE ON SCHEMA extensions TO PUBLIC;
CREATE EXTENSION IF NOT EXISTS pg_textsearch SCHEMA extensions CASCADE;
CREATE EXTENSION IF NOT EXISTS timescaledb SCHEMA extensions CASCADE;
CREATE EXTENSION IF NOT EXISTS vectorscale SCHEMA extensions CASCADE;
CREATE EXTENSION IF NOT EXISTS vector SCHEMA extensions CASCADE;
ALTER DATABASE localai SET search_path TO public, extensions;
CREATE TABLE IF NOT EXISTS model_vectors (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding extensions.vector(1536),
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
ALTER TABLE model_vectors ADD COLUMN embedding extensions.vector(1536);
CREATE INDEX ON model_vectors USING hnsw (embedding vector_cosine_ops);
CREATE TABLE IF NOT EXISTS prompt_embeddings (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding extensions.vector(1536),
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);
ALTER TABLE prompt_embeddings ADD COLUMN embedding extensions.vector(1536);
CREATE INDEX ON prompt_embeddings USING hnsw (embedding vector_cosine_ops);
SET maintenance_work_mem = '1GB';
SET max_parallel_maintenance_workers = 3;
CREATE TABLE IF NOT EXISTS items (
    id bigserial PRIMARY KEY,
    embedding extensions.vector(1536)
);
ALTER TABLE items ADD COLUMN embedding extensions.vector(1536);
CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);