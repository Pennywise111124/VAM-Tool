-- Classes and label kinds for 3D segmentation (points3d) and HD map (lane) tasks, and the number that stands for a class
-- in point files, see docs/03_Data/09_Du_lieu.md. Only adds to classes-v1. Labels already stored are not touched.
--
-- Rollback on a copy, after stopping the backend, only while no label uses the new kinds or classes:
--   ALTER TABLE vam_label_ref MODIFY `kind` enum ('box2d','mask2d','box3d','points3d','lane','boundary',
--       'polygon2d','polyline2d','points2d','ellipse2d','cuboid2d','tag2d') NOT NULL;
--   DELETE FROM vam_class WHERE class_version = 'classes-v1' AND class_key IN ('road_surface', 'building', 'vegetation',
--       'road_edge', 'crosswalk', 'speed_bump', 'stop_sign');
--   UPDATE vam_class SET kinds = REPLACE(kinds, ',points3d', '') WHERE class_version = 'classes-v1' AND class_key IN ('pedestrian', 'cyclist', 'sign');
--   ALTER TABLE vam_class DROP INDEX uk_vam_class_code, DROP COLUMN counted, DROP COLUMN code;
--   ALTER TABLE vam_upload DROP INDEX idx_vam_upload_frame, DROP COLUMN frame;
--   DELETE FROM flyway_schema_history WHERE version = '12';

ALTER TABLE `vam_label_ref`
    MODIFY `kind` enum ('box2d','mask2d','box3d','points3d','lane','boundary',
        'polygon2d','polyline2d','points2d','ellipse2d','cuboid2d','tag2d','map_area','map_point') NOT NULL;

ALTER TABLE `vam_class`
    ADD COLUMN `code`    smallint(5) unsigned DEFAULT NULL COMMENT 'Low 16 bits of a point, from 1. Never changed and never used again',
    ADD COLUMN `counted` tinyint(1)           DEFAULT NULL COMMENT '1 when each object has its own number in point files, 0 for ground and the like',
    ADD UNIQUE KEY `uk_vam_class_code` (`class_version`, `code`);

ALTER TABLE `vam_upload`
    ADD COLUMN `frame` int(11) DEFAULT NULL COMMENT 'Frame of a point file. The one used last is the current file of its frame',
    ADD KEY `idx_vam_upload_frame` (`task_id`, `frame`, `used_at`);

UPDATE `vam_class` SET `kinds` = CONCAT(`kinds`, ',points3d')
WHERE `class_version` = 'classes-v1' AND `class_key` IN ('pedestrian', 'cyclist', 'sign') AND NOT FIND_IN_SET('points3d', `kinds`);

UPDATE `vam_class` SET `code` = FIELD(`class_key`, 'vehicle', 'pedestrian', 'cyclist', 'sign'), `counted` = 1
WHERE `class_version` = 'classes-v1' AND `class_key` IN ('vehicle', 'pedestrian', 'cyclist', 'sign');

INSERT INTO `vam_class` (`class_version`, `class_key`, `name`, `kinds`, `position`, `code`, `counted`)
VALUES ('classes-v1', 'road_surface', 'Road surface', 'points3d', 7, 5, 0),
       ('classes-v1', 'building', 'Building', 'points3d', 8, 6, 0),
       ('classes-v1', 'vegetation', 'Vegetation', 'points3d', 9, 7, 0),
       ('classes-v1', 'road_edge', 'Road edge', 'boundary', 10, NULL, NULL),
       ('classes-v1', 'crosswalk', 'Crosswalk', 'map_area', 11, NULL, NULL),
       ('classes-v1', 'speed_bump', 'Speed bump', 'map_area', 12, NULL, NULL),
       ('classes-v1', 'stop_sign', 'Stop sign', 'map_point', 13, NULL, NULL);
