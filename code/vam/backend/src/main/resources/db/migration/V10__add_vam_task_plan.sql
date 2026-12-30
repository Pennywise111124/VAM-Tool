-- A manager can cancel a task made by mistake, and tell people when a task is due, how urgent it is and what to watch for.
-- Nothing is deleted: a cancelled task keeps its labels and history and can be restored.
--
-- Rollback on a copy, after stopping the backend, only while no task is cancelled:
--   ALTER TABLE vam_task DROP COLUMN due_on, DROP COLUMN priority, DROP COLUMN note,
--     MODIFY `state` enum ('unassigned','annotating','review1','review2','rework','accepted') NOT NULL DEFAULT 'unassigned';
--   DELETE FROM flyway_schema_history WHERE version = '10';

ALTER TABLE `vam_task`
    MODIFY `state` enum ('unassigned','annotating','review1','review2','rework','accepted','cancelled') NOT NULL DEFAULT 'unassigned',
    ADD COLUMN `due_on`   date                         DEFAULT NULL COMMENT 'Last day to finish, a calendar date without a time zone',
    ADD COLUMN `priority` enum ('low','normal','high') NOT NULL DEFAULT 'normal',
    ADD COLUMN `note`     varchar(2000)                DEFAULT NULL COMMENT 'Instructions of the manager';
