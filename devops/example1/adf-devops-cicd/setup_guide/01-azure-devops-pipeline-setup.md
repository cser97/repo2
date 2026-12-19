# Create the Azure Pipelines

This guide creates two Azure DevOps pipeline definitions from the two
different YAML files:

| Azure DevOps pipeline name | YAML file | Purpose |
| --- | --- | --- |
| `ADF-CI` | `build/adf-ci.yml` | Validates ADF source and publishes the `adf-arm` artifact |
| `ADF-CD` | `deploy/adf-cd.yml` | Deploys that artifact to dev, then prod |

The names matter: `deploy/adf-cd.yml` listens for a pipeline named exactly
`ADF-CI`.

## Flow diagram

See the separate [ADF DevOps flow diagram](adf-devops-cicd-flow.md), which
shows the build artifact, dev and prod deployments, approval, and data access.

## Before creating the pipelines

1. Push this repository, including `devops/example1/adf-devops-cicd/`, to
   Azure Repos or GitHub.
2. Replace the `<...>` placeholders in `build/adf-ci.yml`, including
   `ADF_FACTORY_ID`. The factory ID format is:

   ```text
   /subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.DataFactory/factories/<factory-name>
   ```

3. Set up the service connections and variable groups by following
   [02-service-connections-and-variable-groups.md](02-service-connections-and-variable-groups.md).
4. Create the Azure DevOps environments and prod approval described below.

## Create ADF-CI

1. In Azure DevOps, open the project and choose **Pipelines > New pipeline**.
2. Select the repository provider and repository.
3. Choose **Existing Azure Pipelines YAML file**.
4. Select branch `main` and YAML path
   `/devops/example1/adf-devops-cicd/build/adf-ci.yml`.
5. Choose **Run** once to save and run it. The pipeline definition must be
   named `ADF-CI`; if Azure DevOps assigned another name, use the pipeline
   menu (**… > Rename**) to change it.
6. Confirm the run completes and publishes the `adf-arm` artifact.

For Azure Repos, configure a **Build validation** branch policy on `main` to
run `ADF-CI` for pull requests. Azure Repos uses branch policies for PR
validation rather than the YAML `pr:` trigger.

## Create ADF-CD

1. Choose **Pipelines > New pipeline** again and select the same repository.
2. Choose **Existing Azure Pipelines YAML file**.
3. Select branch `main` and YAML path
   `/devops/example1/adf-devops-cicd/deploy/adf-cd.yml`.
4. Save the pipeline with the exact name `ADF-CD`.
5. When prompted, authorize it to use the `adf-dev-deploy` and
   `adf-prod-deploy` variable groups and the Azure service connections.
   Alternatively, authorize it from each variable group's **Pipeline
   permissions** page.

After the setup, a successful `ADF-CI` run on `main` automatically triggers
`ADF-CD`. The dev stage runs first. The prod stage pauses for the approval
configured on the `adf-prod` environment.

## Create environments and production approval

1. Open **Pipelines > Environments > New environment**.
2. Create an environment named `adf-dev`.
3. Repeat and create an environment named `adf-prod`.
4. Open `adf-prod`, choose **… > Approvals and checks**, add an **Approvals**
   check, and select the people or group who may approve production releases.

The YAML refers to these exact environment names. The approval is configured
in Azure DevOps, not stored in the repository.
