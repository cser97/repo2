-- V1.1.0__add_status_column.sql
-- Example incremental change: adds IsActive column to app.Users.

ALTER TABLE app.Users
ADD IsActive BIT NOT NULL CONSTRAINT DF_Users_IsActive DEFAULT (1);
GO
