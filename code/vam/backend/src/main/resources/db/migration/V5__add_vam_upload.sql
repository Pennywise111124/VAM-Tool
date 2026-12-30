-- Files sent for a task before a label uses them. The object in storage is never overwritten.
--
-- Rollback on a copy, after stopping the backend:
--   DROP TABLE vam_upload;
--   DELETE FROM flyway_schema_history WHERE version = '5';

CREATE TABLE `vam_upload`
(
    `id`           char(36)     NOT NULL COMMENT 'UUID, returned as upload_id',
    `task_id`      bigint(20)   NOT NULL,
    `owner`        bigint(20)   NOT NULL,
    `session_ref`  varchar(128) NOT NULL COMMENT 'Reference to the login session, never the token',
    `object_key`   varchar(512) NOT NULL,
    `content_type` varchar(64)  NOT NULL,
    `size`         bigint(20)   NOT NULL,
    `digest`       char(64)     NOT NULL COMMENT 'SHA-256 of the bytes',
    `width`        int(11)      DEFAULT NULL,
    `height`       int(11)      DEFAULT NULL,
    `created_at`   datetime(6)  NOT NULL COMMENT 'UTC',
    `used_at`      datetime(6)  DEFAULT NULL COMMENT 'UTC, set when a label takes the file',
    PRIMARY KEY (`id`),
    KEY `idx_vam_upload_unused` (`used_at`, `created_at`),
    CONSTRAINT `fk_vam_upload_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Uploaded file waiting for a label';
