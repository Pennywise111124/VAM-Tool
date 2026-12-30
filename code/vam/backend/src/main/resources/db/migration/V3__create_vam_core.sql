-- Core tables of VAM, from docs/02_Backend/07_Co_so_du_lieu.md. Only adds tables: no Xtreme1 table is changed.
-- user_id, dataset_id and data_id point at Xtreme1 rows. They have the same type but no foreign key, because
-- Xtreme1 soft-deletes datasets and data, and its own delete paths must keep working for data outside VAM.
-- Rollback, on a copy or before VAM holds data:
--   DROP TABLE vam_background_job, vam_operation, vam_snapshot, vam_message, vam_issue, vam_event_label, vam_event,
--     vam_lane_edge, vam_box_track_meta, vam_label_version, vam_label_ref, vam_assignment, vam_task,
--     vam_frame_asset, vam_frame, vam_sequence, vam_member, vam_dataset_binding, vam_project;
--   DELETE FROM flyway_schema_history WHERE version = '3';

CREATE TABLE `vam_project`
(
    `id`            bigint(20)   NOT NULL AUTO_INCREMENT,
    `name`          varchar(255) NOT NULL,
    `class_version` varchar(64)  NOT NULL COMMENT 'Class catalogue version, e.g. classes-v1',
    `created_at`    datetime(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    `created_by`    bigint(20)   NOT NULL,
    PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='VAM project, the scope of permissions';

CREATE TABLE `vam_dataset_binding`
(
    `id`             bigint(20)  NOT NULL AUTO_INCREMENT,
    `project_id`     bigint(20)  NOT NULL,
    `dataset_id`     bigint(20)  NOT NULL COMMENT 'dataset.id of Xtreme1',
    `source_version` varchar(64) NOT NULL,
    `created_at`     datetime(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_vam_binding_dataset` (`dataset_id`) COMMENT 'Week 1: one project may write to a dataset',
    KEY `idx_vam_binding_project` (`project_id`),
    CONSTRAINT `fk_vam_binding_project` FOREIGN KEY (`project_id`) REFERENCES `vam_project` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Xtreme1 dataset granted to a project';

CREATE TABLE `vam_member`
(
    `project_id` bigint(20)                                   NOT NULL,
    `user_id`    bigint(20)                                   NOT NULL COMMENT 'user.id of Xtreme1',
    `role`       enum ('manager','annotator','review1','review2') NOT NULL,
    `active`     bit(1)                                       NOT NULL DEFAULT b'1',
    PRIMARY KEY (`project_id`, `user_id`, `role`),
    KEY `idx_vam_member_user` (`user_id`),
    CONSTRAINT `fk_vam_member_project` FOREIGN KEY (`project_id`) REFERENCES `vam_project` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Role of a user in a project';

CREATE TABLE `vam_sequence`
(
    `id`              bigint(20)                         NOT NULL AUTO_INCREMENT,
    `project_id`      bigint(20)                         NOT NULL,
    `source_key`      varchar(191)                       NOT NULL COMMENT 'Segment key at the source',
    `dataset_version` varchar(64)                        NOT NULL,
    `status`          enum ('loading','ready','failed')  NOT NULL DEFAULT 'loading',
    `class_version`   varchar(64)                        NOT NULL,
    `created_at`      datetime(6)                        NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_vam_sequence_source` (`project_id`, `source_key`, `dataset_version`),
    CONSTRAINT `fk_vam_sequence_project` FOREIGN KEY (`project_id`) REFERENCES `vam_project` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Driving segment';

CREATE TABLE `vam_frame`
(
    `sequence_id`     bigint(20)   NOT NULL,
    `idx`             int(11)      NOT NULL COMMENT 'Frame number in the source segment, from 0',
    `timestamp_us`    bigint(20)   NOT NULL COMMENT 'Sensor time in microseconds',
    `pose`            json         DEFAULT NULL,
    `calibration_ref` varchar(512) DEFAULT NULL,
    `assets`          json         DEFAULT NULL,
    PRIMARY KEY (`sequence_id`, `idx`),
    KEY `idx_vam_frame_time` (`sequence_id`, `timestamp_us`),
    CONSTRAINT `fk_vam_frame_sequence` FOREIGN KEY (`sequence_id`) REFERENCES `vam_sequence` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Frame of a segment';

CREATE TABLE `vam_frame_asset`
(
    `id`          bigint(20)   NOT NULL AUTO_INCREMENT,
    `sequence_id` bigint(20)   NOT NULL,
    `idx`         int(11)      NOT NULL,
    `sensor_key`  varchar(64)  NOT NULL COMMENT 'FRONT, c42, ...',
    `binding_id`  bigint(20)   NOT NULL,
    `data_id`     bigint(20)   NOT NULL COMMENT 'data.id of Xtreme1, looked up and never computed from the frame number',
    `asset_key`   varchar(191) NOT NULL COMMENT 'Role of the file: image, cloud, calibration, ...',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_vam_asset` (`sequence_id`, `idx`, `sensor_key`, `asset_key`),
    KEY `idx_vam_asset_data` (`data_id`),
    KEY `idx_vam_asset_binding` (`binding_id`),
    CONSTRAINT `fk_vam_asset_frame` FOREIGN KEY (`sequence_id`, `idx`) REFERENCES `vam_frame` (`sequence_id`, `idx`),
    CONSTRAINT `fk_vam_asset_binding` FOREIGN KEY (`binding_id`) REFERENCES `vam_dataset_binding` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Frame and sensor to Xtreme1 data';

CREATE TABLE `vam_task`
(
    `id`          bigint(20)                                                  NOT NULL AUTO_INCREMENT,
    `sequence_id` bigint(20)                                                  NOT NULL,
    `kind`        enum ('box2d','mask2d','box3d','points3d','lane')           NOT NULL,
    `first_idx`   int(11)                                                     NOT NULL,
    `last_idx`    int(11)                                                     NOT NULL COMMENT 'Included',
    `state`       enum ('unassigned','annotating','review1','review2','rework','accepted') NOT NULL DEFAULT 'unassigned',
    `rev`         bigint(20)                                                  NOT NULL DEFAULT '1',
    `box_mode`    enum ('manual','interpolate')                               DEFAULT NULL COMMENT 'Box tasks only',
    `lease_owner` bigint(20)                                                  DEFAULT NULL,
    `lease_until` datetime(6)                                                 DEFAULT NULL COMMENT 'UTC, server clock',
    `lease_id`    varchar(64)                                                 DEFAULT NULL,
    `session_ref` varchar(128)                                                DEFAULT NULL COMMENT 'Reference to the login session, never the token',
    `tab_id`      varchar(64)                                                 DEFAULT NULL,
    `created_at`  datetime(6)                                                 NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`id`),
    KEY `idx_vam_task_state` (`state`),
    KEY `idx_vam_task_first` (`sequence_id`, `first_idx`),
    KEY `idx_vam_task_last` (`sequence_id`, `last_idx`),
    CONSTRAINT `fk_vam_task_first` FOREIGN KEY (`sequence_id`, `first_idx`) REFERENCES `vam_frame` (`sequence_id`, `idx`),
    CONSTRAINT `fk_vam_task_last` FOREIGN KEY (`sequence_id`, `last_idx`) REFERENCES `vam_frame` (`sequence_id`, `idx`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Task. MySQL 5.7 ignores CHECK, so the backend enforces first_idx <= last_idx';

CREATE TABLE `vam_assignment`
(
    `id`          bigint(20)                              NOT NULL AUTO_INCREMENT,
    `task_id`     bigint(20)                              NOT NULL,
    `user_id`     bigint(20)                              NOT NULL,
    `role`        enum ('annotator','review1','review2')  NOT NULL,
    `from_at`     datetime(6)                             NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    `to_at`       datetime(6)                             DEFAULT NULL COMMENT 'UTC, empty while current',
    `is_current`  tinyint(1) GENERATED ALWAYS AS (IF(`to_at` IS NULL, 1, NULL)) STORED,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_vam_assignment_role` (`task_id`, `role`, `is_current`),
    UNIQUE KEY `uk_vam_assignment_user` (`task_id`, `user_id`, `is_current`),
    KEY `idx_vam_assignment_user` (`user_id`, `is_current`),
    CONSTRAINT `fk_vam_assignment_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Who holds which role in a task, history included';

CREATE TABLE `vam_label_ref`
(
    `id`          bigint(20)                                                   NOT NULL AUTO_INCREMENT,
    `task_id`     bigint(20)                                                   NOT NULL,
    `kind`        enum ('box2d','mask2d','box3d','points3d','lane','boundary') NOT NULL,
    `external_id` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin        NOT NULL COMMENT 'Public label id, e.g. a17',
    `track_id`    varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin        DEFAULT NULL COMMENT 'Object id, e.g. xe-17',
    `class_key`   varchar(64)                                                  NOT NULL,
    `source`      varchar(32)                                                  NOT NULL DEFAULT 'manual',
    `rev`         bigint(20)                                                   NOT NULL DEFAULT '1',
    `backend_ref` varchar(191)                                                 DEFAULT NULL,
    `deleted_at`  datetime(6)                                                  DEFAULT NULL COMMENT 'UTC, the whole label',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_vam_label_external` (`task_id`, `external_id`),
    KEY `idx_vam_label_track` (`task_id`, `track_id`),
    CONSTRAINT `fk_vam_label_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Current label, rev names its current version';

CREATE TABLE `vam_label_version`
(
    `label_id`   bigint(20)   NOT NULL,
    `rev`        bigint(20)   NOT NULL,
    `payload`    json         DEFAULT NULL COMMENT 'Geometry and flags',
    `asset_key`  varchar(512) DEFAULT NULL COMMENT 'Immutable file for masks and points',
    `digest`     char(64)     NOT NULL COMMENT 'SHA-256',
    `created_at` datetime(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`label_id`, `rev`),
    CONSTRAINT `fk_vam_version_label` FOREIGN KEY (`label_id`) REFERENCES `vam_label_ref` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Immutable label version';

CREATE TABLE `vam_box_track_meta`
(
    `label_id`        bigint(20) NOT NULL,
    `excluded_frames` json       NOT NULL COMMENT 'Sorted frame numbers deleted one by one, [] when none',
    `rev`             bigint(20) NOT NULL COMMENT 'Always equal to vam_label_ref.rev',
    PRIMARY KEY (`label_id`),
    CONSTRAINT `fk_vam_track_label` FOREIGN KEY (`label_id`) REFERENCES `vam_label_ref` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Per-track data of box labels';

CREATE TABLE `vam_lane_edge`
(
    `from_label` bigint(20)         NOT NULL,
    `to_label`   bigint(20)         NOT NULL,
    `relation`   enum ('successor') NOT NULL DEFAULT 'successor' COMMENT 'Predecessors are derived',
    PRIMARY KEY (`from_label`, `to_label`, `relation`),
    KEY `idx_vam_edge_to` (`to_label`),
    CONSTRAINT `fk_vam_edge_from` FOREIGN KEY (`from_label`) REFERENCES `vam_label_ref` (`id`),
    CONSTRAINT `fk_vam_edge_to` FOREIGN KEY (`to_label`) REFERENCES `vam_label_ref` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Lane graph';

CREATE TABLE `vam_event`
(
    `id`        bigint(20)  NOT NULL AUTO_INCREMENT,
    `task_id`   bigint(20)  NOT NULL,
    `actor`     bigint(20)  NOT NULL,
    `action`    varchar(64) NOT NULL,
    `old_state` varchar(32) DEFAULT NULL,
    `new_state` varchar(32) DEFAULT NULL,
    `reason`    text,
    `at`        datetime(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    `task_rev`  bigint(20)  NOT NULL,
    `client_op` varchar(64) DEFAULT NULL,
    PRIMARY KEY (`id`),
    KEY `idx_vam_event_task` (`task_id`, `id`),
    CONSTRAINT `fk_vam_event_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Append-only history';

CREATE TABLE `vam_event_label`
(
    `id`            bigint(20)  NOT NULL AUTO_INCREMENT,
    `event_id`      bigint(20)  NOT NULL,
    `label_id`      bigint(20)  NOT NULL,
    `frame`         int(11)     DEFAULT NULL COMMENT 'Empty for lanes',
    `rev`           bigint(20)  NOT NULL,
    `source`        varchar(32) NOT NULL,
    `active_ms`     bigint(20)  NOT NULL DEFAULT '0',
    `model_version` varchar(64) DEFAULT NULL,
    PRIMARY KEY (`id`),
    KEY `idx_vam_event_label_event` (`event_id`),
    KEY `idx_vam_event_label_label` (`label_id`, `rev`),
    CONSTRAINT `fk_vam_event_label_event` FOREIGN KEY (`event_id`) REFERENCES `vam_event` (`id`),
    CONSTRAINT `fk_vam_event_label_label` FOREIGN KEY (`label_id`) REFERENCES `vam_label_ref` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Labels and frames touched by an event';

CREATE TABLE `vam_issue`
(
    `id`         bigint(20)                        NOT NULL AUTO_INCREMENT,
    `task_id`    bigint(20)                        NOT NULL,
    `label_id`   bigint(20)                        DEFAULT NULL,
    `anchor`     json                              NOT NULL COMMENT 'Frame and position, kept when the label is deleted',
    `round`      tinyint(4)                        NOT NULL COMMENT '1 or 2',
    `state`      enum ('open','answered','closed') NOT NULL DEFAULT 'open',
    `author`     bigint(20)                        NOT NULL,
    `created_at` datetime(6)                       NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`id`),
    KEY `idx_vam_issue_task` (`task_id`, `round`, `state`),
    KEY `idx_vam_issue_label` (`label_id`),
    CONSTRAINT `fk_vam_issue_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`),
    CONSTRAINT `fk_vam_issue_label` FOREIGN KEY (`label_id`) REFERENCES `vam_label_ref` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Review issue';

CREATE TABLE `vam_message`
(
    `id`         bigint(20)  NOT NULL AUTO_INCREMENT,
    `issue_id`   bigint(20)  NOT NULL,
    `author`     bigint(20)  NOT NULL,
    `body`       text        NOT NULL,
    `created_at` datetime(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`id`),
    KEY `idx_vam_message_issue` (`issue_id`, `created_at`),
    CONSTRAINT `fk_vam_message_issue` FOREIGN KEY (`issue_id`) REFERENCES `vam_issue` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Reply on an issue';

CREATE TABLE `vam_snapshot`
(
    `id`           bigint(20)   NOT NULL AUTO_INCREMENT,
    `task_id`      bigint(20)   NOT NULL,
    `rev`          bigint(20)   NOT NULL,
    `manifest_uri` varchar(512) NOT NULL,
    `digest`       char(64)     NOT NULL COMMENT 'SHA-256',
    `accepted_by`  bigint(20)   NOT NULL,
    `at`           datetime(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_vam_snapshot_rev` (`task_id`, `rev`),
    CONSTRAINT `fk_vam_snapshot_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Accepted version, immutable';

CREATE TABLE `vam_operation`
(
    `task_id`        bigint(20)                                            NOT NULL,
    `actor`          bigint(20)                                            NOT NULL,
    `client_op`      varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    `request_digest` char(64)                                              NOT NULL COMMENT 'SHA-256',
    `result`         json                                                  NOT NULL,
    `created_at`     datetime(6)                                           NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`task_id`, `actor`, `client_op`),
    CONSTRAINT `fk_vam_operation_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Result of each client_op, so a retry is written once';

CREATE TABLE `vam_background_job`
(
    `id`         char(36)                                     NOT NULL COMMENT 'UUID',
    `project_id` bigint(20)                                   NOT NULL,
    `owner`      bigint(20)                                   NOT NULL,
    `kind`       varchar(32)                                  NOT NULL COMMENT 'import, export, ai, ...',
    `state`      enum ('queued','running','done','failed')    NOT NULL DEFAULT 'queued',
    `progress`   tinyint(4)                                   NOT NULL DEFAULT '0' COMMENT 'Percent',
    `input_rev`  bigint(20)                                   DEFAULT NULL,
    `error`      text,
    `output_uri` varchar(512)                                 DEFAULT NULL,
    `created_at` datetime(6)                                  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    PRIMARY KEY (`id`),
    KEY `idx_vam_job_project` (`project_id`, `state`),
    CONSTRAINT `fk_vam_job_project` FOREIGN KEY (`project_id`) REFERENCES `vam_project` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Background job';
