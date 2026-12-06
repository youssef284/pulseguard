#!/bin/sh
# Creates the telemetry service's own login and database.
# The Postgres image runs this once, when its data volume is first created.
# Other services get their own login and database later; none can open this one.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
     -v telemetry_pw="$TELEMETRY_DB_PASSWORD" <<'SQL'
CREATE ROLE telemetry_user LOGIN PASSWORD :'telemetry_pw';
CREATE DATABASE telemetry_db OWNER telemetry_user;
REVOKE ALL ON DATABASE telemetry_db FROM PUBLIC;
SQL
