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
└── metadata/
    └── lineage.yml                        # Ontology / column lineage (ignored by DACPAC build)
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
   - `AZURE_SERVICE_CONNECTION`
   - `DEV_SQL_SERVER`, `DEV_SQL_DB`, `DEV_SQL_USER`, `DEV_SQL_PASSWORD`
   - `PROD_SQL_SERVER`, `PROD_SQL_DB`, `PROD_SQL_USER`, `PROD_SQL_PASSWORD`
2. **Create Environments** (**Pipelines → Environments**):
   - `dev-sql`
   - `prod-sql` → add **Approvals and checks** so a lead/DBA approves before Production deployment runs.
3. **Service Connection:** Create an Azure Resource Manager service connection in **Project settings → Service connections** and set `AZURE_SERVICE_CONNECTION` in `sql-credentials` to its exact Azure DevOps name.
4. **Data safety:** `AdditionalArguments: '/p:BlockOnPossibleDataLoss=true'` is enabled on Prod so deployments stop automatically if a change would drop data.

---

## Learning Template vs. Real Production

The **folder layout and file types** (`.sqlproj`, `dbo/Tables/`, `dbo/Views/`, `dbo/Stored Procedures/`, `Scripts/PreDeployment/`, `Scripts/PostDeployment/`, `azure-pipelines.yml`) are the same standard pattern used in real production teams.

However, this example is simplified for learning. Before using it in a real organization's production environment, you would typically add:
- **Real Azure wiring:** Set `AZURE_SERVICE_CONNECTION` in the variable group to your org's Azure Resource Manager service connection name and wire up separate Variable Groups or **Azure Key Vault**.
- **Passwordless auth:** Use **Microsoft Entra ID / Managed Identity** instead of SQL username/password.
- **Networking:** Run deployments on a **self-hosted agent** inside your VNet if the Azure SQL DB uses a private endpoint.
- **Extra safety checks:** Run a `DeployReport` / dry-run step on Pull Requests, use separate **`.publish.xml` profiles** per environment, and add automated approval gates/branch policies on `main`.
- **Up-to-date SDK version:** Pin the latest stable `Microsoft.Build.Sql` version in `.sqlproj` instead of the preview tag.

---

## Office DevOps Checklist: File-by-File Updates

When adapting this template to your real office Azure DevOps project, update the following:

### 1. `azure-pipelines.yml`
- **`azureSubscription`**: Set `AZURE_SERVICE_CONNECTION` in the `sql-credentials` variable group to your org's Azure Resource Manager service connection name (used by both `Deploy_Dev` and `Deploy_Prod`).
- **`paths.include` and `projectPath`**: Update `devops/example3/...` to match the real folder path in your repo.
- **`branches.include`**: Change `main` if your default branch is named differently (e.g., `master` or `prod`).
- **Variable group (`sql-credentials`)**: Match your existing Library variable group name and make sure it defines:
  - `AZURE_SERVICE_CONNECTION`
  - `DEV_SQL_SERVER`, `DEV_SQL_DB`, `DEV_SQL_USER`, `DEV_SQL_PASSWORD`
  - `PROD_SQL_SERVER`, `PROD_SQL_DB`, `PROD_SQL_USER`, `PROD_SQL_PASSWORD`
- **Environments**: Create `dev-sql` and `prod-sql` under **Pipelines → Environments** (with **Approvals and checks** on `prod-sql`).
- **Auth type (if SQL login is disabled):** Change `AuthenticationType: 'server'` to Entra ID / Managed Identity / Service Principal per your org policy.

### 2. `MyDatabase.sqlproj`
- **`<Name>`**: Rename `MyDatabase` to your real database name (and update `MyDatabase.dacpac` in `azure-pipelines.yml` to match).
- **`<Sdk Name="Microsoft.Build.Sql" Version="..." />`**: Replace `0.1.12-preview` with the latest stable version supported by your build agent / Visual Studio.
- **`<DSP>`**: Keep `SqlAzureV12DatabaseSchemaProvider` for Azure SQL Database.

### 3. `Scripts/` folder
- **`Script.PreDeployment.sql`**: Leave minimal unless you need data cleanup or prep *before* a table change.
- **`Script.PostDeployment.sql`**: Add seed/lookup data (`INSERT`s) here if needed. Wrap statements in `IF NOT EXISTS (...)` or `MERGE` so they are safe to re-run on every deployment.

### 4. `dbo/` folder
- Replace the sample `Users.sql`, `vw_ActiveUsers.sql`, and `usp_GetActiveUsers.sql` with your real tables, views, and stored procedures (or import your existing DB schema using Visual Studio / Azure Data Studio *Schema Compare* or *Extract DACPAC*).
