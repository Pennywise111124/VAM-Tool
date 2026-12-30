-- More shapes for the 2D task (vam_task.kind stays box2d): polygon with holes, polyline, points, ellipse, cuboid drawn on
-- the image, and a tag for a whole frame. Labels already stored are not touched.
--
-- Rollback on a copy, after stopping the backend, only while no label of these kinds exists:
--   ALTER TABLE vam_label_ref MODIFY `kind` enum ('box2d','mask2d','box3d','points3d','lane','boundary') NOT NULL;
--   UPDATE vam_class SET kinds = REPLACE(kinds, ',polygon2d,polyline2d,points2d,ellipse2d,cuboid2d,tag2d', '');
--   UPDATE vam_class SET kinds = REPLACE(kinds, ',polyline2d,points2d', '');
--   DELETE FROM flyway_schema_history WHERE version = '7';

ALTER TABLE `vam_label_ref`
    MODIFY `kind` enum ('box2d','mask2d','box3d','points3d','lane','boundary',
        'polygon2d','polyline2d','points2d','ellipse2d','cuboid2d','tag2d') NOT NULL;

UPDATE `vam_class` SET `kinds` = CONCAT(`kinds`, ',polygon2d,polyline2d,points2d,ellipse2d,cuboid2d,tag2d') WHERE FIND_IN_SET('box2d', `kinds`);
UPDATE `vam_class` SET `kinds` = CONCAT(`kinds`, ',polyline2d,points2d') WHERE FIND_IN_SET('lane', `kinds`) OR FIND_IN_SET('boundary', `kinds`);
