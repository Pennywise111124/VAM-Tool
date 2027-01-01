-- The built-in admin account of Xtreme1 has a publicly known password, so nobody may use it.
-- Runs after V1 and V2, only when MySQL creates a new data directory. Flyway does not read this folder.
UPDATE `user` SET `password` = 'locked' WHERE `username` = 'admin';
