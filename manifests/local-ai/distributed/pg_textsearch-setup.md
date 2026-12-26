# PostgreSQL "pg_textsearch" Integration Setup

## Pre-requirement:
- **LocalAI Version**: v5.2.0
- **Model**: qwen-3-5-9b (loaded)
- **Distributed Mode**: OFF (single-node)
- **Vector Engine**: Database-mode (postgres) (See guide for how to setup PostgreSQL with pgvector-setup.md)
- **Target**: PostgreSQL with pg_textsearch

## Configuration Steps

### Step 1: Install PostgreSQL "pg_textsearch" Extension
```text
# Install pgvector extension (if not already installed)
# Required PostgreSQL 17+:
# Source URL: https://github.com/timescale/pg_textsearch
1. Download the precompiled binary and extract
2. Copy to your PostgreSQL instance using "docker cp file local_path container_path"
3. Install the package with dpkg -i
4. Configure the extension
```

### Step 2: Configure for your existing PostgreSQL or pgvector
```text
# Make sure the previous step 1 success
1. Main postgresql.conf
  a. Uncomment -> dynamic_library_path = '$libdir' (enabled library path)
  b. Uncomment & add -> shared_preload_libraries = 'pg_textsearch'
2. Configure in docker-compose.yaml
  [command] = ["postgres", "-c", "shared_preload_libraries=pg_textsearch"
3. Restart and check postgres services
```

### Step 3: After configured you should be able to add Collection to Knowledge section