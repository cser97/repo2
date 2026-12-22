-- SAMPLE VIEW: Replace with your real view name, columns, and SELECT query.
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
