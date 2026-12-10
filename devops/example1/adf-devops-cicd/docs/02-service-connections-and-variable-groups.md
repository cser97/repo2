# Service connections and variable groups

There are two Azure Resource Manager service connections because dev and prod
should have separate Azure permissions. The connection is used by the
deployment agent to apply ARM templates; it is **not** the identity that the
ADF pipeline uses to read ADLS or write to SQL.

## Create the Azure service connections

Create these names exactly; they are used as values in the variable groups:

| Connection name | Azure scope |
| --- | --- |
| `sc-azure-dev` | Development subscription/resource group |
| `sc-azure-prod` | Production subscription/resource group |

For each connection:

1. In Azure DevOps, open **Project settings > Service connections**.
2. Choose **New service connection > Azure Resource Manager**.
3. Choose **Workload identity federation (automatic)** when available. This
   avoids storing a long-lived client secret in Azure DevOps.
4. Select the correct subscription and, when possible, scope the connection
   to only the resource group containing that environment's Data Factory.
5. Name the connection `sc-azure-dev` or `sc-azure-prod` as shown above.
6. Do not grant access to every pipeline. Authorize `ADF-CD` only.

The service connection's identity needs permission to deploy the factory's
ARM template in its resource group. `Contributor` scoped to that resource
group is a straightforward starter permission; use a narrower custom role if
your organization requires it. The prod connection must not have dev-only
permissions, and vice versa.

If automatic workload identity federation is unavailable in your tenant, ask
an Azure DevOps/Azure administrator to create the approved service connection
method. Do not paste credentials into YAML or commit them to Git.

## Create the dev variable group

1. Open **Pipelines > Library > Variable groups > Add**.
2. Name the group `adf-dev-deploy`.
3. Add these variables with your actual development values:

| Variable | Example format | Secret? |
| --- | --- | --- |
| `azureServiceConnection` | `sc-azure-dev` | No |
| `subscriptionId` | Azure subscription GUID | No |
| `resourceGroupName` | `rg-adf-dev` | No |
| `location` | `eastus` | No |
| `factoryName` | Development ADF name | No |
| `adlsUrl` | `https://<account>.dfs.core.windows.net` | No |
| `sqlServer` | `<server>.database.windows.net` | No |
| `sqlDatabase` | Development database name | No |

4. Open **Pipeline permissions** for the group and authorize `ADF-CD`.

## Create the prod variable group

Repeat the steps above and create a group named `adf-prod-deploy`. Use the
production values and set `azureServiceConnection` to `sc-azure-prod`.
Authorize `ADF-CD` to use this group as well.

Variable names must match the YAML exactly, including capitalization. The
`azureServiceConnection` value must match the service connection's name.
These example linked services use managed identity, so there should be no SQL
password or storage key in either group.
