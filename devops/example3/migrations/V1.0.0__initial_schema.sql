-- V1.0.0__initial_schema.sql
-- Baseline schema creation. Run once on a new database.
-- For an existing production DB, run: flyway baseline -baselineVersion=1.0.0

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'app')
BEGIN
    EXEC('CREATE SCHEMA app');
END;
GO
