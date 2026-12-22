-- SAMPLE TABLE: Replace schema, table name, and columns with your real table definition.
-- NOTE: Azure SQL automatically creates [dbo].[UsersHistory] and [dbo].[Users_Ledger]
-- when you deploy this table with SYSTEM_VERSIONING = ON and LEDGER = ON.
CREATE TABLE [dbo].[Users]
(
    [UserId]    INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    [Email]     NVARCHAR(255)     NOT NULL UNIQUE,
    [FullName]  NVARCHAR(150)     NOT NULL,
    [IsActive]  BIT               NOT NULL CONSTRAINT [DF_Users_IsActive] DEFAULT (1),
    [CreatedAt] DATETIME2         NOT NULL CONSTRAINT [DF_Users_CreatedAt] DEFAULT (SYSUTCDATETIME()),
    [ValidFrom] DATETIME2 GENERATED ALWAYS AS ROW START HIDDEN NOT NULL,
    [ValidTo]   DATETIME2 GENERATED ALWAYS AS ROW END   HIDDEN NOT NULL,
    PERIOD FOR SYSTEM_TIME ([ValidFrom], [ValidTo])
)
WITH
(
    SYSTEM_VERSIONING = ON (HISTORY_TABLE = [dbo].[UsersHistory]),  -- Optional: rename history table
    LEDGER = ON
);
GO
