-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create models table for vector embeddings
CREATE TABLE IF NOT EXISTS model_vectors (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding_vector vector,
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index for fast vector similarity search
-- 1. Set the explicit dimension on the column
ALTER TABLE model_vectors
ALTER COLUMN embedding_vector TYPE vector(1536);

-- 2. Create the model_vectors using HNSW index
CREATE INDEX ON model_vectors USING hnsw (embedding_vector vector_cosine_ops);

-- Create embeddings table for prompt embeddings
CREATE TABLE IF NOT EXISTS prompt_embeddings (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding_vector vector,
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index for prompt embeddings
-- 1. Set the explicit dimension on the column
ALTER TABLE prompt_embeddings
ALTER COLUMN embedding_vector TYPE vector(1536);

-- 2. Create the prompt_embeddings using HNSW index
CREATE INDEX ON prompt_embeddings USING hnsw (embedding_vector vector_cosine_ops);

-- Fixing "could not resize shared memory segment"
SET maintenance_work_mem = '1GB';
SET max_parallel_maintenance_workers = 3;
CREATE TABLE items (
    id bigserial PRIMARY KEY,
    embedding vector(1536) -- Replace 1536 with your model's output dimension
);
CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);