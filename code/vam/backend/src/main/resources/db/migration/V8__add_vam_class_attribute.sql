-- Attributes that a project declares for a class, as in CVAT. Values are part of each label version, so no label is touched.
-- Drawing order (z) and group also live in the label version and need no column.
--
-- Rollback on a copy, after stopping the backend:
--   DROP TABLE vam_class_attribute;
--   DELETE FROM flyway_schema_history WHERE version = '8';

CREATE TABLE `vam_class_attribute`
(
    `project_id` bigint(20)                                            NOT NULL,
    `class_key`  varchar(64)                                           NOT NULL,
    `attr_key`   varchar(32)                                           NOT NULL COMMENT 'Name in the data, never changes',
    `name`       varchar(100)                                          NOT NULL COMMENT 'Shown to people',
    `type`       enum ('select','radio','checkbox','number','text')    NOT NULL COMMENT 'Never changes',
    `mutable`    tinyint(1)                                            NOT NULL COMMENT 'May differ between the frames of one object. Never changes',
    `options`    json DEFAULT NULL COMMENT 'Choices of select and radio, or min, max and step of number',
    `default_value` json                                               NOT NULL,
    `position`   int(11)                                               NOT NULL,
    `active`     tinyint(1)                                            NOT NULL COMMENT '0 when removed. Values already stored stay readable',
    PRIMARY KEY (`project_id`, `class_key`, `attr_key`),
    CONSTRAINT `fk_vam_attribute_project` FOREIGN KEY (`project_id`) REFERENCES `vam_project` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Attributes of a class in one project';
