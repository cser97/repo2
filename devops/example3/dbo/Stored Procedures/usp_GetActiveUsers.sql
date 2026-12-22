-- SAMPLE STORED PROCEDURE: Replace with your real procedure name, parameters, and logic.
CREATE PROCEDURE [dbo].[usp_GetActiveUsers]
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        [UserId],
        [Email],
        [FullName],
        [CreatedAt]
    FROM [dbo].[vw_ActiveUsers]
    ORDER BY [CreatedAt] DESC;
END;
GO
