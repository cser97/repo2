# Azure DevOps Services

- **Azure Repos** hosts Git repositories and pull requests.
- **Azure Boards** tracks work such as tasks, bugs, and features.
- **Azure Pipelines** runs automated builds, checks, and deployments.
- **Azure Test Plans** helps teams organize and run tests.
- **Azure Artifacts** hosts packages that projects can use.

For a data engineer starting with DevOps, prioritize **Repos** and
**Pipelines** first. Boards is useful for understanding and tracking team work.
The other services depend on how your organization works.

## Which service does what?

```mermaid
flowchart TD
    A["Your data-engineering work"]
    B["Azure Boards<br/>Plan and track tasks"]
    C["Azure Repos<br/>Store code and history"]
    D["Azure Pipelines<br/>Run checks and deployments"]
    E["Azure Test Plans<br/>Organize manual tests"]
    F["Azure Artifacts<br/>Share software packages"]

    A --> B
    A --> C
    C -->|"Code changes can trigger"| D
    A --> E
    D -->|"Can publish or use"| F
```

**Boards** helps the team organize work. **Repos** stores versioned files such
as SQL scripts and ADF definitions. **Pipelines** runs automated steps on those
files. **Test Plans** organizes manual testing, while **Artifacts** stores
packages that projects may need.

For your first hands-on learning, follow the path from **Repos** to
**Pipelines**: store a change in Git, then let a pipeline check or deploy it.
