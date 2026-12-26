-- Verification queries for vector engine
-- Run after schema.sql to confirm setup

-- Check current user
SELECT current_user;

-- Check vector extension is loaded
SELECT extname, extversion FROM pg_extension 
WHERE extname = 'vector';

-- List vector columns in public schema
SELECT 
    table_name,
    column_name,
    data_type,
    udt_name
FROM information_schema.columns
WHERE table_schema = 'public'
    AND data_type LIKE '%vector%'
ORDER BY table_name, column_name;

-- Check indexes on vector columns
SELECT 
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename IN ('model_vectors', 'prompt_embeddings', 'items')
ORDER BY tablename, indexname;

-- Check table row counts
SELECT 
    table_name,
    table_type,
    row_count
FROM information_schema.tables
WHERE table_schema = 'public'
    AND table_name IN ('model_vectors', 'prompt_embeddings', 'items');

-- Test vector dimension (if table has data)
SELECT 
    id,
    embedding_dimension,
    ARRAY_LENGTH(embedding, 1) as actual_dimension
FROM model_vectors
LIMIT 1;

-- Summary
SELECT 
    'Schema Setup Complete' as status,
    count(*) as vector_tables
FROM information_schema.columns
WHERE table_schema = 'public'
    AND data_type LIKE '%vector%';
