-- seed_faults.sql
-- Plant known problems so the health checks have something to find.
-- Run as SYS or SYSTEM against your test database.
-- WARNING: Never run this on a production database!

-- ============================================================
-- Fault 1: Fill a tablespace close to its limit
-- ============================================================
-- Create a small tablespace and a table that fills most of it
CREATE TABLESPACE ts_almost_full
  DATAFILE '/opt/oracle/oradata/FREE/ts_almost_full01.dbf'
  SIZE 2M
  AUTOEXTEND OFF;

CREATE TABLE demo_fill_tbs (
  id    NUMBER,
  pad   VARCHAR2(4000)
) TABLESPACE ts_almost_full;

-- Insert rows until the tablespace is ~90 % full
BEGIN
  FOR i IN 1..200 LOOP
    INSERT INTO demo_fill_tbs VALUES (i, RPAD('X', 4000, 'X'));
  END LOOP;
  COMMIT;
EXCEPTION
  WHEN OTHERS THEN
    COMMIT;   -- partial fill is fine
END;
/

-- ============================================================
-- Fault 2: Create an invalid object
-- ============================================================
-- A view that depends on a table we then drop
CREATE TABLE demo_fault_src (col1 NUMBER);
CREATE OR REPLACE VIEW demo_fault_view AS SELECT col1 FROM demo_fault_src;
DROP TABLE demo_fault_src;
-- demo_fault_view is now INVALID

-- ============================================================
-- Fault 3: Simulate a long-running session
-- ============================================================
-- Open a second SQL*Plus window and run:
--   BEGIN DBMS_LOCK.SLEEP(7200); END;
-- That session will show up as active for 2 hours.
-- (Automated version: uncomment and run in a background job)
-- BEGIN DBMS_SCHEDULER.CREATE_JOB(
--   job_name   => 'DEMO_LONG_JOB',
--   job_type   => 'PLSQL_BLOCK',
--   job_action => 'BEGIN DBMS_LOCK.SLEEP(7200); END;',
--   start_date => SYSTIMESTAMP,
--   enabled    => TRUE
-- ); END;
-- /

-- ============================================================
-- Fault 4: Create a blocking lock scenario
-- ============================================================
-- Session A:
--   UPDATE demo_fill_tbs SET pad = 'LOCKED' WHERE id = 1;
--   -- do NOT commit
-- Session B (a different connection):
--   UPDATE demo_fill_tbs SET pad = 'WAITING' WHERE id = 1;
--   -- this will block until Session A commits or rolls back

-- ============================================================
-- Cleanup (run after testing)
-- ============================================================
-- DROP TABLE demo_fill_tbs;
-- DROP VIEW demo_fault_view;
-- DROP TABLESPACE ts_almost_full INCLUDING CONTENTS AND DATAFILES;
