# PostgreSQL Vector Database Integration Setup

This is the instruction to guide you how to setup PostgreSQL with Vector Engine integration

### Pre-requirements:

- **LocalAI Version**: v5.2.0
- **Model**: qwen-3-5-9b (loaded)
- **Distributed Mode**: OFF (single-node)
- **Vector Engine**: File-based (current)
- **Target**: PostgreSQL with vector extension

### Required PostgreSQL Connection Environment Configuration

- **LOCALAI_COLLECTIONS_DB_PATH**: /data/collections
- **LOCALAI_COLLECTIONS_VECTOR_ENGINE**: postgres
- **LOCALAI_COLLECTIONS_DATABASE_URL**: postgresql://USER:PASSWORD@HOST:PORT/database
- **LOCALAI_COLLECTIONS_STATE_DIR**: /data
- **LOCALAI_COLLECTIONS_EMBEDDING_MODEL**: granite-embedding-107m-multilingual

### Required Schema for Vector Storage

Save this query as pgvector.sql and run it in your PostgreSQL database to setup the schema (Assumed database=localai and user=localai but replace with your DB)

```sql
-- Create the database and assign the owner
CREATE DATABASE localai OWNER localai;
-- Select user to run querry
SET ROLE localai;
SELECT current_user;
GRANT ALL PRIVILEGES ON DATABASE localai TO localai;
-- 1. Allow creating and accessing objects in the schema
GRANT ALL ON SCHEMA public TO localai;

-- 2. Grant access to all existing tables and sequences
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO localai;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO localai;

-- 3. Ensure future tables and sequences created by the current admin user are also accessible
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO localai;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO localai;

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create models table for vector embeddings
CREATE TABLE IF NOT EXISTS model_vectors (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embedding vector,
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index for fast vector similarity search
ALTER TABLE model_vectors
ALTER COLUMN embedding TYPE vector(1536);
CREATE INDEX IF NOT EXISTS ON model_vectors USING hnsw (embedding vector_cosine_ops);

-- Create embeddings table for prompt embeddings
CREATE TABLE IF NOT EXISTS prompt_embeddings (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(255) NOT NULL,
    embeddin vector,
    embedding_dimension INT NOT NULL,
    embedding_model VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create index for prompt embeddings & fix memory issue
ALTER TABLE prompt_embeddings
ALTER COLUMN embedding TYPE vector(1536);
CREATE INDEX IF NOT EXISTS ON prompt_embeddings USING hnsw (embedding vector_cosine_ops);
SET maintenance_work_mem = '1GB';
SET max_parallel_maintenance_workers = 3;
CREATE TABLE items (
    id bigserial PRIMARY KEY,
    embedding vector(1536)
);
CREATE INDEX items_hnsw ON items USING hnsw (embedding vector_cosine_ops);
```

## Configuration Steps

### Step 1: Install PostgreSQL pgvector extension
```bash
# Install pgvector extension (if not already installed)
# For PostgreSQL 15+:
# 1. From source: https://github.com/pgvector/pgvector (Follow instructions to build & install)
# 2. Install with package manager (required >= PostgreSQL 17.x)
#   a. Debian/Ubuntu: sudo apt update && sudo apt install postgresql-<version>-pgvector
#   b. Alpine: apk update && apk add --no-cache postgresql-pgvector
# 3. Using docker official image pgvector/pgvector:pg{version}
# 4. Run "pgvector.sql" to setup the schema in your database
# 5. Enable extension in postgresql: CREATE EXTENSION IF NOT EXISTS vector;
# 6. Restart postgres service to apply changes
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
