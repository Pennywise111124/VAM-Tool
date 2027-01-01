-- An account that a lead creates starts with a temporary password. Its owner chooses another one before the first session.
-- Accounts that exist already keep 0, so nobody is locked out by the upgrade.
--
-- An older backend ignores the column and lets temporary passwords log in. Before going back to one, list the accounts
-- with must_change_password = 1 and give each a random password, or restore the copy made before the upgrade.
--
-- Rollback on a copy, after stopping the backend:
--   ALTER TABLE user DROP COLUMN must_change_password;
--   DELETE FROM flyway_schema_history WHERE version = '13';

ALTER TABLE `user`
    ADD COLUMN `must_change_password` tinyint(1) NOT NULL DEFAULT 0 COMMENT '1 until the owner replaces the password a lead has set';
