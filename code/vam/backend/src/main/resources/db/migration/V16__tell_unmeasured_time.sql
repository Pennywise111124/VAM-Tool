-- active_ms is NULL when nobody measured the time, so that 0 only means less than a millisecond.
-- No page sent the time before this version, so every 0 that is stored was never measured.
--
-- Rollback on a copy, after stopping the backend:
--   UPDATE vam_event_label SET active_ms = 0 WHERE active_ms IS NULL;
--   ALTER TABLE vam_event_label MODIFY `active_ms` bigint(20) NOT NULL DEFAULT '0';
--   DELETE FROM flyway_schema_history WHERE version = '16';

ALTER TABLE `vam_event_label`
    MODIFY `active_ms` bigint(20) DEFAULT NULL COMMENT 'Time a person worked on the label, on its first row of the event. NULL when not measured';

UPDATE `vam_event_label` SET `active_ms` = NULL WHERE `active_ms` = 0;
