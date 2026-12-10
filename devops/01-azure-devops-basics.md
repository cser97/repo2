# Azure DevOps: Basic Ideas

- **Version control** keeps a history of files and lets people work on changes
  safely. Git is the version-control system commonly used with Azure DevOps.
- **Repository (repo)** is the project folder and its version history.
- **Branch** is a separate line of work. Make changes in a branch so the
  stable main branch is not changed unexpectedly.
- **Commit** is a saved, named set of changes.
- **Pull request (PR)** is a request to review and merge a branch into another
  branch.
- **Automation** means having a tool repeat steps, such as validating files or
  deploying a pipeline, instead of doing them manually each time.

A typical flow is: make a branch, commit a change, open a PR, review and merge
it, then let an automated pipeline validate or deploy it.

## How a change gets into the project

```mermaid
flowchart TD
    A["Main branch: shared project history"]
    B["Create a branch: separate workspace for your change"]
    C["Edit a file"]
    D["Commit: save a named change"]
    E["Open a pull request: ask for review"]
    F{"Approved?"}
    G["Merge into main"]
    H["Revise the branch and update the pull request"]

    A --> B --> C --> D --> E --> F
    F -->|"Yes"| G
    F -->|"Not yet"| H --> D
```

Read the map from top to bottom. **Main** is the shared version of the
project. A **branch** gives you a safe place to make a change without
immediately changing main. A **commit** records your work. A **pull request**
lets teammates review it. If changes are requested, update your branch and
commit again; once approved, the change can be merged into `main`.

**Data-engineering example:** Update a SQL script by creating a branch,
editing the script, committing the change, and opening a pull request. The
team can review it before it becomes part of the shared project.

## Commit versus pull request

```mermaid
flowchart TD
    A["Edit the SQL file on your branch"]
    B["Commit: record the change in your branch"]
    C["Push: send your branch to Azure Repos"]
    D["Pull request: ask the team to review the change"]
    E{"Review approved?"}
    F["Merge the change into main"]
    G["Make an update and commit again"]

    A --> B --> C --> D --> E
    E -->|"Yes"| F
    E -->|"Changes requested"| G --> C
```

The **commit** is your saved change. **Push** sends your branch to the shared
repository so others can see it. The **pull request** is the review
conversation; it is not the change itself.

**Remember:** commit = save a change; pull request = ask for review.

## What automation does

```mermaid
flowchart TD
    A["Change is merged into main"]
    B["Pipeline starts automatically"]
    C["Pipeline checks the project files"]
    D{"Checks passed?"}
    E["Save an artifact for deployment"]
    F["Read the logs and fix the issue"]
    G["Commit a fix and open a pull request"]

    A --> B --> C --> D
    D -->|"Yes"| E
    D -->|"No"| F --> G
```

Automation means the computer repeats agreed steps for the team. In the ADF
example, a pipeline can check ADF files and, if they pass, save an
**artifact**: a packaged output that a deployment pipeline can use. If a check
fails, logs help the team find what needs fixing.

**Remember:** the pipeline is the worker; the artifact is its saved output.
