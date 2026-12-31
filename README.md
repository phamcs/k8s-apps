# k8s-apps
Kubernetes Application

SELECT pid, datname, usename, application_name, state, state_change, query
FROM pg_stat_activity
WHERE state IN ('idle', 'idle in transaction')
  AND pid <> pg_backend_pid();

SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = 'artifactory'
  AND state = 'idle'
  AND pid <> pg_backend_pid();

SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = 'gitlabhq_production'
  AND state = 'idle'
  AND pid <> pg_backend_pid();

-- Kill idle transactions
SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = 'localai'
  AND state = 'idle'
  AND pid <> pg_backend_pid();

SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE state = 'idle'
  AND state_change < now() - interval '10 minutes'
  AND pid <> pg_backend_pid();

SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE state = 'idle in transaction'
  AND pid <> pg_backend_pid();

ALTER DATABASE localai SET idle_session_timeout = '10min';

ALTER DATABASE localai SET idle_in_transaction_session_timeout = '5min';