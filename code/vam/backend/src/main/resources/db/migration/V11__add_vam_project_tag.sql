-- Tags of a whole frame, such as the weather. Each project names its own, apart from the catalogue of object classes.
-- Their attributes are in vam_class_attribute under the same key.
--
-- Rollback on a copy, after stopping the backend, only while no label uses a tag of a project:
--   DROP TABLE vam_project_tag;
--   DELETE FROM flyway_schema_history WHERE version = '11';

CREATE TABLE `vam_project_tag`
(
    `project_id` bigint(20)   NOT NULL,
    `tag_key`    varchar(64)  NOT NULL COMMENT 'Name in the data, never changes and never equals a class key',
    `name`       varchar(100) NOT NULL COMMENT 'Shown to people',
    `position`   int(11)      NOT NULL,
    `active`     tinyint(1)   NOT NULL COMMENT '0 when removed. Labels that have it stay valid',
    PRIMARY KEY (`project_id`, `tag_key`),
    CONSTRAINT `fk_vam_tag_project` FOREIGN KEY (`project_id`) REFERENCES `vam_project` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Tags that a project puts on whole frames';
