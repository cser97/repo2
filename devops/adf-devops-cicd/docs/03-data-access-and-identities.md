# Data access and managed identities

Two different identity types are involved. Keep their jobs separate:

| Identity | Used for | Where to grant access |
| --- | --- | --- |
| Azure DevOps service connection (`sc-azure-dev` / `sc-azure-prod`) | Deploying the ARM template | Azure Resource Manager at the environment's resource group |
| Each Data Factory's system-assigned managed identity | Running the copy pipeline | ADLS Gen2 and that environment's Azure SQL database |

The Azure DevOps connection does not run the data copy. The Data Factory
managed identity does not authorize Azure DevOps to deploy.

## Enable and grant Data Factory identities

1. In the Azure portal, open each Data Factory and enable its **System
   assigned** managed identity.
2. On the shared ADLS Gen2 account, grant each factory identity **Storage Blob
   Data Reader** access to the source container. If using ACLs instead of an
   RBAC role, grant directory traversal (`Execute`) on parent folders and
   read access to the CSV.
3. On the SQL server, configure a Microsoft Entra administrator if one is not
   already configured.
4. In the dev database, run `sql/create-customers-table.sql` after replacing
   its placeholder with the dev factory's managed identity name.
5. In the prod database, run the same script using the prod factory's
   managed identity name.
6. Configure storage/SQL firewall rules or private endpoints so each
   factory's integration runtime can reach the services.

The SQL script creates `dbo.Customers`, creates a contained database user for
the specified factory identity, and grants that identity insert permission.
Run it once per environment/database; do not grant the dev identity write
access to the prod database.

## Shared ADLS considerations

Both factories can read the same ADLS account. If their data should be
isolated, use separate containers/folders and grant each identity only the
required path permissions. This sample reads from `raw/customers/customers.csv`.
