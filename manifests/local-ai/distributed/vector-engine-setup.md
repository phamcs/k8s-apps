# PostgreSQL Vector Engine Database Integration Setup

This is the instruction to guide you how to setup PostgreSQL with Vector Engine integration. This is to replace the default "Chromem" which write to sqlite.

## Pre-requirements:

- **LocalAI Version**: v5.2.0
- **Model**: Any (loaded)
- **Distributed Mode**: OFF or ON (single-node or multiple nodes)
- **Vector Engine**: File-based (current)
- **Target**: PostgreSQL with pgvector & pg_textsearch extensions
- **PostgreSQL**: 17+

### Required PostgreSQL Connection Environment Configuration

- **LOCALAI_COLLECTIONS_DB_PATH**: /data/collections
- **LOCALAI_COLLECTIONS_VECTOR_ENGINE**: postgres
- **LOCALAI_COLLECTIONS_DATABASE_URL**: postgresql://USER:PASSWORD@HOST:PORT/database
- **LOCALAI_COLLECTIONS_STATE_DIR**: /data
- **LOCALAI_COLLECTIONS_EMBEDDING_MODEL**: granite-embedding-107m-multilingual

### Required Schema for Vector Storage

Save this query as pgvector.sql and run it in your PostgreSQL database to setup the schema (Assumed database=localai and user=localai but replace with your DB)

```sql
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
CREATE EXTENSION IF NOT EXISTS vectorscale SCHEMA extensions CASCADE;
CREATE EXTENSION IF NOT EXISTS vector SCHEMA extensions CASCADE;
ALTER DATABASE localai SET search_path TO public, extensions;
-- Create models table for vector embeddings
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
-- Create index for fast vector similarity search
CREATE INDEX ON model_vectors USING hnsw (embedding vector_cosine_ops);
-- Create embeddings table for prompt embeddings
CREATE TABLE IF NOT EXISTS prompt_embeddings (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding extensions.vector(1536),
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);
ALTER TABLE prompt_embeddings ADD COLUMN embedding extensions.vector(1536);
-- Create index for prompt embeddings & fix memory issue
CREATE INDEX ON prompt_embeddings USING hnsw (embedding vector_cosine_ops);
SET maintenance_work_mem = '1GB';
SET max_parallel_maintenance_workers = 3;
CREATE TABLE IF NOT EXISTS items (
    id bigserial PRIMARY KEY,
    embedding extensions.vector(1536)
);
ALTER TABLE items ADD COLUMN embedding extensions.vector(1536);
CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);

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
```

## Configuration Steps

### Step 1: Install PostgreSQL & extensions
```text
# Install pgvector extension (if not already installed)
# Install pg_textsearch extension (if not already installed)
# For PostgreSQL 15+:
# 1. pgvector -> https://github.com/pgvector/pgvector
# 2. pg_textsearch -> https://github.com/timescale/pg_textsearch
# 3. Using docker official image timescale/timescaledb-ha:pg{version}-all (Recommended)
# 4. Run "tsdb-pg18-schema.sql" to setup the schema in your database
# 5. Restart postgres service to apply changes
```

### Step 2: Configure Model for kNN Router
```json
{
  "classifier": "knn",
  "knn": {
    "embedding_model": "qwen-3-5-9b",
    "embedding_dimensions": 2048,
    "storage_backend": "postgresql",
    "connection_string": "postgresql://user:password@localhost:5432/localai"
  }
}
```

### Step 3: Create Database User
```sql
CREATE USER localai WITH ENCRYPTED PASSWORD 'your_secure_password';
GRANT USAGE ON SCHEMA public TO localai;
GRANT INSERT, SELECT, DELETE ON ALL TABLES IN SCHEMA public TO localai;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO localai;
```

### Step 4: Update Model Configuration
The model needs to be configured with:
- `classifier: knn`
- `knn.embedding_model`: the model name
- `knn.storage_backend`: postgresql
- `knn.connection_string`: database connection

## Setup Commands

### Option A: Using Docker (Recommended for Development)
```bash
# Start PostgreSQL container with pgvector
docker run -d \
  --name localai-postgres \
  -e POSTGRES_USER=localai \
  -e POSTGRES_PASSWORD=your_password \
  -e POSTGRES_DB=localai \
  -v /models/postgres-data:/var/lib/postgresql/data \
  -p 5432:5432 \
  pgvector/pgvector:pg15
```

### Option B: Native Installation
```bash
# Install PostgreSQL
apt-get install postgresql postgresql-contrib

# Install pgvector extension
apt-get install postgresql-15-pgvector

# Or compile from source
git clone https://github.com/pgvector/pgvector.git
cd pgvector
make
make install

# Initialize database
sudo -u postgres psql -c "CREATE DATABASE localai;"
sudo -u postgres psql -d localai -c "CREATE EXTENSION vector;"
```

## Integration Architecture

```
┌─────────────────┐
│   qwen-3-5-9b   │
│   (Embeddings)  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  kNN Router     │
│   (Classification) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│ PostgreSQL       │◄───│  Connection     │
│ Vector Tables    │     │  String        │
└─────────────────┘     └─────────────────┘
```

## Required Environment Variables

```bash
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432
export POSTGRES_USER=localai
export POSTGRES_PASSWORD=your_secure_password
export POSTGRES_DB=localai_vectors
```

## Connection Testing

```bash
# Test connection
psql -h localhost -U localai -d localai_vectors -c "SELECT version();"

# Test vector operations
psql -h localhost -U localai -d localai_vectors -c "
SELECT * FROM model_vectors LIMIT 10;
SELECT embedding_vector FROM model_vectors LIMIT 1;
"
```

## Next Steps

1. **Choose deployment method** (Docker vs native)
2. **Set database credentials** (USER, PASSWORD, HOST, PORT)
3. **Create database and schema**
4. **Configure model with kNN classifier**
5. **Test connection and vector operations**

## Security Considerations

- Use strong passwords for database users
- Consider using environment variables for secrets
- Enable SSL/TLS for production deployments
- Implement connection pooling for high-traffic scenarios
