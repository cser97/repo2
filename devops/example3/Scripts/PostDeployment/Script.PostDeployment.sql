/*
  Post-Deployment Script Template
  ---------------------------------------------------------------------------
  Runs AFTER the DACPAC schema diff is applied.
  Must be idempotent (safe to run multiple times) because it runs on every deploy.
*/
PRINT 'Running post-deployment script...';
GO
