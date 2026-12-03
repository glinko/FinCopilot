#!/bin/sh
# Empty PostgreSQL volumes only. Never an application migration or data reset.
set -eu
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<'SQL'
\getenv app_password FINCOPILOT_APP_PASSWORD
\getenv migrator_password FINCOPILOT_MIGRATOR_PASSWORD
\getenv keycloak_password KEYCLOAK_DB_PASSWORD
\getenv instance_id FINCOPILOT_INSTANCE_ID
CREATE ROLE fincopilot_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'migrator_password';
CREATE ROLE fincopilot_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'app_password';
CREATE ROLE keycloak_dev LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'keycloak_password';
REVOKE CONNECT ON DATABASE postgres FROM PUBLIC;
REVOKE CONNECT ON DATABASE template1 FROM PUBLIC;
CREATE DATABASE fincopilot_demo OWNER fincopilot_migrator;
REVOKE ALL ON DATABASE fincopilot_demo FROM PUBLIC;
GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_app;
CREATE DATABASE keycloak_dev OWNER keycloak_dev;
REVOKE ALL ON DATABASE keycloak_dev FROM PUBLIC;
\connect fincopilot_demo
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA app AUTHORIZATION fincopilot_migrator;
GRANT USAGE ON SCHEMA app TO fincopilot_app;
ALTER DEFAULT PRIVILEGES FOR ROLE fincopilot_migrator IN SCHEMA app GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO fincopilot_app;
ALTER DEFAULT PRIVILEGES FOR ROLE fincopilot_migrator IN SCHEMA app GRANT USAGE, SELECT ON SEQUENCES TO fincopilot_app;
CREATE SCHEMA infra AUTHORIZATION fincopilot_admin;
CREATE TABLE infra.environment_guard (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  environment text NOT NULL CHECK (environment = 'development'),
  data_mode text NOT NULL CHECK (data_mode = 'synthetic'),
  project text NOT NULL CHECK (project = 'fincopilot-dev'),
  instance_id text NOT NULL CHECK (instance_id ~ '^[a-f0-9]{32}$')
);
INSERT INTO infra.environment_guard VALUES (true, 'development', 'synthetic', 'fincopilot-dev', :'instance_id');
GRANT USAGE ON SCHEMA infra TO fincopilot_app, fincopilot_migrator;
GRANT SELECT ON infra.environment_guard TO fincopilot_app, fincopilot_migrator;
\connect keycloak_dev
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT ALL ON SCHEMA public TO keycloak_dev;
SQL
