# Example 3: Azure SQL Database Versioning with Azure DevOps (Flyway)

This example shows how to manage **Azure SQL Database** schema changes using **versioned migrations** and **Azure DevOps Pipelines** instead of running SQL scripts manually in Production.

---

## Folder Structure

```text
example3/
├── README.md
├── azure-pipelines.yml            # CI/CD pipeline (Validate → Dev → Prod)
├── migrations/                    # Versioned scripts (run ONCE in order, never edit after merge)
│   ├── V1.0.0__initial_schema.sql
│   ├── V1.0.1__add_users_table.sql
│   └── V1.1.0__add_status_column.sql
├── repeatable/                    # Repeatable scripts (re-run automatically when changed)
│   └── R__vw_active_users.sql
└── config/
    ├── flyway.dev.conf            # Non-secret Flyway settings for Dev
    └── flyway.prod.conf           # Non-secret Flyway settings for Prod
```

---

## How Versioning Works

1. **Migration scripts (`migrations/V<version>__<description>.sql`)**
   - Notice the **double underscore `__`** between version and description.
   - Flyway creates a tracking table (`dbo.flyway_schema_history`) inside your Azure SQL database.
   - Each script runs **exactly once** in version order (`1.0.0` → `1.0.1` → `1.1.0`).
   - **Rule:** Never edit a `V*` script after it has been merged/deployed. To make another change, add a new file (e.g. `V1.1.1__fix_index.sql`).

2. **Repeatable scripts (`repeatable/R__<description>.sql`)**
   - Used for views, stored procedures, and functions (`CREATE OR ALTER ...`).
   - Flyway checks a checksum of the file and re-runs it **only when its contents change**.

3. **Pipeline Flow (`azure-pipelines.yml`)**
   - **Validate:** Checks that migration files follow the `V<version>__<desc>.sql` naming rule.
   - **Deploy_Dev:** Runs `flyway migrate` against the Dev Azure SQL database automatically on merge to `main`.
   - **Deploy_Prod:** Runs `flyway migrate` against the Prod Azure SQL database **after manual approval** on the `prod-sql` Azure DevOps Environment.

---

## Setup Checklist in Azure DevOps

1. **Create Variable Group** (**Pipelines → Library**) named `sql-credentials` with secret variables:
   - `DEV_SQL_JDBC_URL`, `DEV_SQL_USER`, `DEV_SQL_PASSWORD`
   - `PROD_SQL_JDBC_URL`, `PROD_SQL_USER`, `PROD_SQL_PASSWORD`
2. **Create Environments** (**Pipelines → Environments**):
   - `dev-sql`
   - `prod-sql` → add **Approvals and checks** so a lead/DBA must approve before Prod deployment runs.
3. **Existing Production DB?**
   - Run `flyway baseline -baselineVersion=1.0.0` once on Prod so Flyway starts tracking from the current schema without re-running `V1.0.0`.
