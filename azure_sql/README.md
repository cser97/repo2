# Azure SQL & DP-800 — Code Syntax Index

Copy-pasteable T-SQL, security, and Vector/RAG syntax guides paired 1-to-1 with [`repo1/azure/azure_sql/`](https://github.com/cser97/repo1/tree/main/azure/azure_sql).

## Syntax Guides

| # | Syntax Guide | Visual Counterpart (`repo1`) | Key Topics |
| :--- | :--- | :--- | :--- |
| 01 | [`01-core-t-sql.md`](01-core-t-sql.md) | [`01-core-t-sql.md`](https://github.com/cser97/repo1/blob/main/azure/azure_sql/01-core-t-sql.md) | Temporal, Ledger, Graph, In-Memory & External tables, constraints, `IDENTITY`/`SEQUENCE`, `VIEW`/`iTVF`/`PROCEDURE`, JSON, Regex/Fuzzy, SQL MCP |
| 02 | [`02-security-performance.md`](02-security-performance.md) | [`02-security-performance.md`](https://github.com/cser97/repo1/blob/main/azure/azure_sql/02-security-performance.md) | Entra ID users (`FROM EXTERNAL PROVIDER`), `CREATE ROLE`/`ALTER ROLE`, Least Privilege, DDM (`UNMASK`), RLS, DMVs, Query Store, Parameter Sniffing, Columnstore, Partitioning |
| 03 | [`03-ai-cicd-integration.md`](03-ai-cicd-integration.md) | [`03-ai-cicd-integration.md`](https://github.com/cser97/repo1/blob/main/azure/azure_sql/03-ai-cicd-integration.md) | `.sqlproj`/`.dacpac`/`SqlPackage`, CT & CDC, `VECTOR` & external models, DiskANN & hybrid RRF, in-DB RAG, Data API Builder (DAB) |
