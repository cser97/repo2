# Azure Databricks Agent Starter (`devops/example2/adb-agent-starter/`)

A minimal, practical starter implementing the workflow described in [`agents/1.adb_agent.md`](../../../agents/1.adb_agent.md) using **Databricks Asset Bundles (DAB)**, **pytest**, and **GitHub Copilot Agent mode**.

## Structure

```text
adb-agent-starter/
├── README.md                       # Setup & usage guide
├── databricks.yml                  # Databricks Asset Bundle config (dev target)
├── src/
│   └── transform_customers.py      # Sample PySpark transformation
├── tests/
│   └── test_transform.py           # Minimal validation tests
└── .github/
    └── copilot-instructions.md     # Repo-level guardrails for Copilot Agent mode
```

## Quick Setup

1. **Authenticate Databricks CLI** (never commit tokens):
   ```bash
   databricks configure --host https://<your-dev-workspace>.azuredatabricks.net
   ```
2. **Validate the bundle config:**
   ```bash
   databricks bundle validate -t dev
   ```
3. **Run local unit tests first** (fast feedback before spinning up a cluster):
   ```bash
   pytest tests/test_transform.py -v
   ```
4. **Deploy & run on dev:**
   ```bash
   databricks bundle deploy -t dev
   databricks bundle run transform_customers_job -t dev
   ```

## Running the Agent Loop

Open this folder in VS Code with **GitHub Copilot Agent mode**. It will automatically pick up `.github/copilot-instructions.md` as guardrails. Give it a task like:

> Add a `country_upper` column to `transform_customers()` in `src/transform_customers.py`, update `tests/test_transform.py`, run `pytest`, and summarize the diff before committing.
