# PostgreSQL Vector Database Integration Setup

## Current Environment Status
- **LocalAI Version**: v5.2.0
- **Model**: qwen-3-5-9b (loaded)
- **Distributed Mode**: OFF (single-node)
- **Vector Engine**: File-based (current)
- **Target**: PostgreSQL with vector extension

## PostgreSQL Connection Configuration

### Connection String Template
```
postgresql://USER:PASSWORD@HOST:PORT/database
```

### Required Schema for Vector Storage

Create a PostgreSQL database with vector support:

```sql
-- Select user to run querry
SET ROLE localai;
SELECT current_user;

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
ALTER TABLE model_vectors
ALTER COLUMN embedding_vector TYPE vector(1536);
CREATE INDEX IF NOT EXISTS ON model_vectors USING hnsw (embedding_vector vector_cosine_ops);

-- Create embeddings table for prompt embeddings
CREATE TABLE IF NOT EXISTS prompt_embeddings (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding_vector vector,
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index for prompt embeddings & fix memory issue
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
```

## Configuration Steps

### Step 1: Install PostgreSQL pgvector Extension
```bash
# Install pgvector extension (if not already installed)
# For PostgreSQL 15+:
# curl -O https://github.com/pgvector/pgvector/releases/latest/download/pgvector-<version>.sql
# psql -f pgvector.sql
```

### Step 2: Configure Model for kNN Router
```json
{
  "classifier": "knn",
  "knn": {
    "embedding_model": "qwen-3-5-9b",
    "embedding_dimensions": 2048,
    "storage_backend": "postgresql",
    "connection_string": "postgresql://user:password@localhost:5432/localai_vectors"
  }
}
```

### Step 3: Create Database User
```sql
CREATE USER localai WITH ENCRYPTED PASSWORD 'your_secure_password';
GRANT USAGE ON SCHEMA public TO localai;
GRANT CREATE, INSERT, SELECT, DELETE ON ALL TABLES IN SCHEMA public TO localai;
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
  -e POSTGRES_DB=localai_vectors \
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
sudo -u postgres psql -c "CREATE DATABASE localai_vectors;"
sudo -u postgres psql -d localai_vectors -c "CREATE EXTENSION vector;"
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
