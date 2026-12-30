-- Class catalogue of VAM and the file behind each frame asset.
-- Adds tables and one empty column, so data written under V3 is kept.
--
-- Rollback on a copy, after stopping the backend:
--   ALTER TABLE vam_frame_asset DROP COLUMN file_id;
--   DROP TABLE vam_class_mapping, vam_class;
--   DELETE FROM flyway_schema_history WHERE version = '4';

CREATE TABLE `vam_class`
(
    `class_version` varchar(64)  NOT NULL COMMENT 'e.g. classes-v1',
    `class_key`     varchar(64)  NOT NULL,
    `name`          varchar(255) NOT NULL COMMENT 'Shown to people, never used for lookups',
    `kinds`         varchar(255) NOT NULL COMMENT 'Label kinds that accept the class, separated by commas',
    `position`      int(11)      NOT NULL,
    PRIMARY KEY (`class_version`, `class_key`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Registered class catalogue, a published version never changes';

INSERT INTO `vam_class` (`class_version`, `class_key`, `name`, `kinds`, `position`)
VALUES ('classes-v1', 'vehicle', 'Xe', 'box2d,mask2d,box3d,points3d', 1),
       ('classes-v1', 'pedestrian', 'Người đi bộ', 'box2d,box3d', 2),
       ('classes-v1', 'cyclist', 'Xe đạp có người đi', 'box2d,box3d', 3),
       ('classes-v1', 'sign', 'Biển báo', 'box2d,box3d', 4),
       ('classes-v1', 'lane', 'Tim làn', 'lane', 5),
       ('classes-v1', 'lane_line', 'Vạch đường', 'boundary', 6);

CREATE TABLE `vam_class_mapping`
(
    `binding_id` bigint(20)  NOT NULL,
    `class_id`   bigint(20)  NOT NULL COMMENT 'dataset_class.id of Xtreme1',
    `class_key`  varchar(64) NOT NULL,
    PRIMARY KEY (`binding_id`, `class_id`),
    CONSTRAINT `fk_vam_mapping_binding` FOREIGN KEY (`binding_id`) REFERENCES `vam_dataset_binding` (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT ='Class of a bound dataset to a class of the catalogue';

ALTER TABLE `vam_frame_asset`
    ADD COLUMN `file_id` bigint(20) DEFAULT NULL COMMENT 'file.id of Xtreme1, checked against data.content';
