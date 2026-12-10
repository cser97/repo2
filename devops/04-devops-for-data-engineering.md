# DevOps for Data Engineering

DevOps practices can be applied to data-engineering assets such as:

- Azure Data Factory pipelines, datasets, linked services, and triggers.
- SQL scripts, schema changes, and database deployment definitions.
- Data platform infrastructure and configuration.
- Validation and deployment processes for these assets.

## Example workflow

A team can store ADF source files in Git, validate them when changes are
proposed, publish a deployment artifact, and deploy that artifact to development
and then production.

Access to data and environments should be limited to the identities and people
that need it. Pipeline permissions and deployments should follow the
organization's approval and release procedures.
