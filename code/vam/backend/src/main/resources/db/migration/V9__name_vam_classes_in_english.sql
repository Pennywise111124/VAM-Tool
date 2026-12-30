-- The interface is in English, so the names of the first catalogue are too.
-- Only the shown names change. Labels and exports use class_key.
--
-- Rollback on a copy, after stopping the backend: set the names of V4 again and
--   DELETE FROM flyway_schema_history WHERE version = '9';

UPDATE `vam_class`
SET `name` = CASE `class_key`
                 WHEN 'vehicle' THEN 'Vehicle'
                 WHEN 'pedestrian' THEN 'Pedestrian'
                 WHEN 'cyclist' THEN 'Cyclist'
                 WHEN 'sign' THEN 'Traffic sign'
                 WHEN 'lane' THEN 'Lane center'
                 WHEN 'lane_line' THEN 'Lane line'
                 ELSE `name` END
WHERE `class_version` = 'classes-v1';
