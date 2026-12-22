-- R__vw_active_users.sql
-- Repeatable migration: re-runs automatically whenever this file changes.
-- Always use CREATE OR ALTER for views, stored procedures, and functions.

CREATE OR ALTER VIEW app.vw_ActiveUsers
AS
SELECT
    UserId,
    Email,
    FullName,
    CreatedAt
FROM app.Users
WHERE IsActive = 1;
GO
