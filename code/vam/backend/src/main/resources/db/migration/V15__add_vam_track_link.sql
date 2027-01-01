-- A long segment is split into tasks, so one object that crosses the split has another object id on each side.
-- A row here says that two ids are the same object. No label is changed. A removed link keeps its row.
--
-- Rollback on a copy, after stopping the backend:
--   DROP TABLE vam_track_link;
--   DELETE FROM flyway_schema_history WHERE version = '15';

CREATE TABLE `vam_track_link`
(
    `id`          bigint(20)                                            NOT NULL AUTO_INCREMENT,
    `left_task`   bigint(20)                                            NOT NULL COMMENT 'Ends right before right_task begins',
    `left_track`  varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    `right_task`  bigint(20)                                            NOT NULL,
    `right_track` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    `created_by`  bigint(20)                                            NOT NULL,
    `created_at`  datetime(6)                                           NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    `removed_by`  bigint(20)                                            DEFAULT NULL,
    `removed_at`  datetime(6)                                           DEFAULT NULL COMMENT 'UTC, empty while the link holds',
    `is_current`  tinyint(1) GENERATED ALWAYS AS (IF(`removed_at` IS NULL, 1, NULL)) STORED,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_vam_track_link_left` (`left_task`, `left_track`, `right_task`, `is_current`),
    UNIQUE KEY `uk_vam_track_link_right` (`right_task`, `right_track`, `left_task`, `is_current`),
    CONSTRAINT `fk_vam_track_link_left` FOREIGN KEY (`left_task`) REFERENCES `vam_task` (`id`),
    CONSTRAINT `fk_vam_track_link_right` FOREIGN KEY (`right_task`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='The same object in two tasks that follow each other';
