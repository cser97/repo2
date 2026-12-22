# Example 3: Azure SQL Database with DACPAC (`.sqlproj`) & Azure DevOps

This example shows how to manage **Azure SQL Database** schema changes using a **state-based SQL Database Project (`.sqlproj` / DACPAC)** and **Azure DevOps Pipelines** instead of running SQL scripts manually in Production.

---

## Folder Structure

```text
example3/
├── README.md
├── azure-pipelines.yml                    # CI/CD pipeline (Build DACPAC → Deploy Dev → Deploy Prod)
├── MyDatabase.sqlproj                     # SDK-style SQL Database Project (Microsoft.Build.Sql)
├── dbo/
│   ├── Tables/
│   │   └── Users.sql                      # Desired table definition
│   ├── Views/
│   │   └── vw_ActiveUsers.sql             # Desired view definition
│   └── Stored Procedures/
│       └── usp_GetActiveUsers.sql         # Desired stored procedure definition
└── Scripts/
    ├── PreDeployment/
    │   └── Script.PreDeployment.sql       # Runs BEFORE schema diff is applied
    └── PostDeployment/
        └── Script.PostDeployment.sql      # Runs AFTER schema diff (seed/lookup data)
```

---

## How DACPAC Works

1. **You edit the desired state** of tables, views, or stored procedures directly in `dbo/` (no need to write `ALTER TABLE` scripts manually).
2. **Build stage** compiles `MyDatabase.sqlproj` into a single artifact: `MyDatabase.dacpac`.
3. **Deploy stage** uses Azure DevOps's built-in `SqlAzureDacpacDeployment@1` task to compare `MyDatabase.dacpac` against the target Azure SQL Database and automatically generate & execute the required diff.
4. **Prod approval gate:** `Deploy_Prod` pauses for manual approval on the `prod-sql` Azure DevOps Environment before applying changes to Production.

---

## Setup Checklist in Azure DevOps

1. **Create Variable Group** (**Pipelines → Library**) named `sql-credentials` with secret variables:
   - `DEV_SQL_SERVER`, `DEV_SQL_DB`, `DEV_SQL_USER`, `DEV_SQL_PASSWORD`
   - `PROD_SQL_SERVER`, `PROD_SQL_DB`, `PROD_SQL_USER`, `PROD_SQL_PASSWORD`
2. **Create Environments** (**Pipelines → Environments**):
   - `dev-sql`
   - `prod-sql` → add **Approvals and checks** so a lead/DBA approves before Production deployment runs.
3. **Service Connection:** Create an Azure Resource Manager service connection in **Project settings → Service connections** and replace `<your-azure-service-connection>` in `azure-pipelines.yml`.
4. **Data safety:** `AdditionalArguments: '/p:BlockOnPossibleDataLoss=true'` is enabled on Prod so deployments stop automatically if a change would drop data.
