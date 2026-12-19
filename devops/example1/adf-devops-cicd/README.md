# ADF DevOps CI/CD: ADLS Gen2 to Azure SQL

This example copies a headered CSV file from one ADLS Gen2 account into
environment-specific Azure SQL databases. The dev and prod factories have
separate identities and separate Azure DevOps deployment permissions.

## Project layout

```text
devops/example1/adf-devops-cicd/
├── adf/                          # ADF source files committed to Git
├── build/adf-ci.yml              # Validate source and publish ARM artifact
├── deploy/adf-cd.yml             # Deploy the artifact to dev, then prod
├── setup_guide/                  # Azure DevOps setup instructions
├── package.json                  # ADF Utilities dependency
└── sql/create-customers-table.sql
```

## Deployment flow

1. A developer pushes or merges ADF changes to `main`.
2. **ADF-CI** validates the ADF source and publishes one `adf-arm` artifact.
3. **ADF-CD** deploys that artifact to the dev factory.
4. After dev succeeds, Azure DevOps waits for the approval configured on
   `adf-prod`, then deploys the same artifact to the prod factory.

See the [Mermaid flow diagram](setup_guide/adf-devops-cicd-flow.md).
The CD pipeline and its Azure DevOps setup are documented here:

1. [Create the ADF-CI and ADF-CD pipelines](setup_guide/01-azure-devops-pipeline-setup.md)
2. [Create service connections and variable groups](setup_guide/02-service-connections-and-variable-groups.md)
3. [Configure factory identities and data permissions](setup_guide/03-data-access-and-identities.md)

## ADF sample setup

The ADF project uses `adf/` as its Git root. Connect the development factory
to this repository and use `main` as the collaboration branch. Replace the
storage and SQL placeholders in `adf/linkedService/` and set
`ADF_FACTORY_ID` in `build/adf-ci.yml` to the development factory's resource
ID.

Create `dbo.Customers` in each SQL database using
`sql/create-customers-table.sql`, replacing the managed-identity placeholder
with that environment's factory identity. Upload a CSV to
`raw/customers/customers.csv` with columns
`customer_id,first_name,last_name,email`.

The linked services use managed identity. Do not put SQL passwords, storage
keys, or other credentials in these files.

## Checks

The ADF JSON resources and both Azure Pipelines YAML files were syntax-checked
locally. An Azure deployment still requires the Azure DevOps connections,
variable groups, environments, resource permissions, and values described in
the setup guides.
