-- =====================================================================
-- init_all.sql - build the database from scratch: run from this folder as root,
--   mysql -u root -p -e "source init_all.sql"
-- It drops the travelgo database and runs the six scripts in order.
-- =====================================================================
source 01_schema.sql

source 02_seed.sql

source 03_views.sql

source 04_triggers.sql

source 05_procedures.sql

source 06_events.sql
