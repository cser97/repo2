CREATE VIEW [dbo].[vw_ActiveUsers]
AS
SELECT
    [UserId],
    [Email],
    [FullName],
    [CreatedAt]
FROM [dbo].[Users]
WHERE [IsActive] = 1;
GO
