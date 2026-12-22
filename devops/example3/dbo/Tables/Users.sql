CREATE TABLE [dbo].[Users]
(
    [UserId]    INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    [Email]     NVARCHAR(255)     NOT NULL UNIQUE,
    [FullName]  NVARCHAR(150)     NOT NULL,
    [IsActive]  BIT               NOT NULL CONSTRAINT [DF_Users_IsActive] DEFAULT (1),
    [CreatedAt] DATETIME2         NOT NULL CONSTRAINT [DF_Users_CreatedAt] DEFAULT (SYSUTCDATETIME())
);
GO
