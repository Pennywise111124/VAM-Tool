-- What an export or an import did, shown at /jobs/{id}.
--
-- Rollback on a copy, after stopping the backend:
--   ALTER TABLE vam_background_job DROP COLUMN report;
--   DELETE FROM flyway_schema_history WHERE version = '6';

ALTER TABLE `vam_background_job`
    ADD COLUMN `report` json DEFAULT NULL COMMENT 'Counts, id map, warnings and data left out';
