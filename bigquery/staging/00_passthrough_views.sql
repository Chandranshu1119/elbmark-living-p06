-- Creates p06_staging (EU) and one explicit-column pass-through view per p06_raw table.
-- Run as a script in BigQuery Studio. @@location is required because scripts default to US.
SET @@location = 'EU';

CREATE SCHEMA IF NOT EXISTS `project-f7c3b2b3-28fe-443e-b14.p06_staging`
OPTIONS (location = 'EU', description = 'Thin cleanup views over p06_raw and the GA4 export');

FOR t IN (
  SELECT table_name, STRING_AGG(CONCAT('`', column_name, '`'), ', ' ORDER BY ordinal_position) AS cols
  FROM `project-f7c3b2b3-28fe-443e-b14.p06_raw`.INFORMATION_SCHEMA.COLUMNS
  GROUP BY table_name
) DO
  EXECUTE IMMEDIATE FORMAT(
    "CREATE OR REPLACE VIEW `project-f7c3b2b3-28fe-443e-b14.p06_staging.stg_%s` OPTIONS(description='Pass-through of p06_raw.%s with explicit columns') AS SELECT %s FROM `project-f7c3b2b3-28fe-443e-b14.p06_raw.%s`",
    t.table_name, t.table_name, t.cols, t.table_name);
END FOR;
