-- A lead may send only a part of the tasks of a project to review 2 (FR-11). Without a row here every task has two reviews, as before.
-- A list is drawn once and its rows are never changed, so it shows later who was chosen and why.
--
-- Rollback on a copy, after stopping the backend:
--   DROP TABLE vam_sample_task, vam_sample;
--   DELETE FROM flyway_schema_history WHERE version = '14';

CREATE TABLE `vam_sample`
(
    `id`         bigint(20)   NOT NULL AUTO_INCREMENT,
    `project_id` bigint(20)   NOT NULL,
    `percent`    tinyint(4)   NOT NULL COMMENT 'Share of the tasks that go to review 2, 1 to 99',
    `reason`     varchar(500) NOT NULL,
    `created_by` bigint(20)   NOT NULL,
    `created_at` datetime(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT 'UTC',
    `stopped_by` bigint(20)   DEFAULT NULL,
    `stopped_at` datetime(6)  DEFAULT NULL COMMENT 'UTC. From then on its open tasks have two reviews again',
    PRIMARY KEY (`id`),
    KEY `idx_vam_sample_project` (`project_id`),
    CONSTRAINT `fk_vam_sample_project` FOREIGN KEY (`project_id`) REFERENCES `vam_project` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='One draw of the tasks that go to review 2';

CREATE TABLE `vam_sample_task`
(
    `sample_id` bigint(20) NOT NULL,
    `task_id`   bigint(20) NOT NULL,
    `picked`    tinyint(1) NOT NULL COMMENT '1 when the task goes to review 2',
    PRIMARY KEY (`sample_id`, `task_id`),
    KEY `idx_vam_sample_task` (`task_id`),
    CONSTRAINT `fk_vam_sample_task_sample` FOREIGN KEY (`sample_id`) REFERENCES `vam_sample` (`id`),
    CONSTRAINT `fk_vam_sample_task_task` FOREIGN KEY (`task_id`) REFERENCES `vam_task` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Tasks of a draw';
