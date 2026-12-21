# Copilot Agent Instructions (ADB Agent Starter)

## Workflow
1. Read `src/` and `tests/` before editing.
2. Make the smallest change needed to satisfy the request.
3. Run `pytest tests/test_transform.py -v` locally before deploying to Databricks.
4. Only use the `dev` target (`databricks bundle validate -t dev` / `deploy -t dev` / `run ... -t dev`).
5. Cap retries at 3 attempts. If a test or job still fails, stop and summarize the error log.
6. Present the diff and test results before committing or pushing.

## Guardrails
- Do NOT target production workspaces, production clusters, or `main`.
- Do NOT hardcode PATs, Entra ID secrets, or connection strings.
- Do NOT drop or overwrite tables without explicit human approval.
