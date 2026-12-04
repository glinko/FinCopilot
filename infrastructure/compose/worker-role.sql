-- Run only by the guarded operator on the owned development target after0009.
-- Role password is set separately on stdin by configure-worker.py.
ALTER ROLE fincopilot_worker NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4;
REVOKE ALL ON DATABASE fincopilot_demo FROM fincopilot_worker;
GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_worker;
REVOKE ALL ON SCHEMA app,public FROM fincopilot_worker;
REVOKE ALL ON ALL TABLES IN SCHEMA app FROM fincopilot_worker;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA app FROM fincopilot_worker;
GRANT USAGE ON SCHEMA infra,worker TO fincopilot_worker;
GRANT SELECT ON infra.environment_guard TO fincopilot_worker;
REVOKE ALL ON ALL TABLES IN SCHEMA worker FROM fincopilot_worker;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA worker FROM fincopilot_worker;
GRANT EXECUTE ON FUNCTION worker.run_demo(uuid,uuid,uuid,uuid,integer,uuid) TO fincopilot_worker;
GRANT EXECUTE ON FUNCTION worker.record_failure(uuid,uuid,uuid,uuid,integer,uuid,text) TO fincopilot_worker;
