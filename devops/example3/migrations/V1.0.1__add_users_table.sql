-- V1.0.1__add_users_table.sql
-- Adds the core users table. Never edit this file once deployed.

CREATE TABLE app.Users (
    UserId      INT IDENTITY(1,1) PRIMARY KEY,
    Email       NVARCHAR(255) NOT NULL UNIQUE,
    FullName    NVARCHAR(150) NOT NULL,
    CreatedAt   DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
GO
