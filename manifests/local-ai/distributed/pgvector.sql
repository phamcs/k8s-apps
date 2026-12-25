SET ROLE localai;
SELECT current_user;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS model_vectors (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding_vector vector,
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
ALTER TABLE model_vectors
ALTER COLUMN embedding_vector TYPE vector(1536);
CREATE INDEX IF NOT EXISTS ON model_vectors USING hnsw (embedding_vector vector_cosine_ops);
CREATE TABLE IF NOT EXISTS prompt_embeddings (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding_vector vector,
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);
ALTER TABLE prompt_embeddings
ALTER COLUMN embedding_vector TYPE vector(1536);
CREATE INDEX IF NOT EXISTS ON prompt_embeddings USING hnsw (embedding_vector vector_cosine_ops);
SET maintenance_work_mem = '1GB';
SET max_parallel_maintenance_workers = 3;
CREATE TABLE items (
    id bigserial PRIMARY KEY,
    embedding vector(1536)
);
CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);