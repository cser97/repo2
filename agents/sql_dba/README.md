# SQL DBA — Azure SQL MCP Server Example

This folder contains **reference / explanation files only** (not a live deployment or GitHub Actions setup) showing how to connect a **VS Code / GitHub Copilot agent** to **Azure SQL Database** using an **MCP (Model Context Protocol) server** (see [3.sql_dq_agent.md](../3.sql_dq_agent.md)).

> **Non-production reference:** Do **not** point these example files at production with write access. The sample tool (`check_duplicates`) is strictly **read-only**, and `mcp.json` is an example template rather than an active `.vscode/mcp.json` file.

## Files

- [`mcp.json`](mcp.json) — Example VS Code MCP server configuration (uses placeholders, no hardcoded secrets).
- [`sql_mcp_server.py`](sql_mcp_server.py) — Minimal Python `FastMCP` + `pyodbc` server exposing an allowlisted `check_duplicates` tool.

## Local vs. Remote Hosting

| Mode | Where the MCP server runs | What you put in `.vscode/mcp.json` | Best for |
| --- | --- | --- | --- |
| **Local (`stdio`)** | On your own machine as a background process started and stopped by VS Code | `"command"` + `"args"` + `"env"` (`SQL_CONNECTION_STRING`) | Solo dev work — zero hosting cost or setup |
| **Remote (HTTP/SSE)** | Hosted on Azure (e.g., Container Apps or App Service) | `"type": "http"` + `"url": "https://<your-app>/mcp"` | Sharing one server across a team, or reaching a private Azure SQL DB inside a VNet with Managed Identity |

In both modes, VS Code **never** queries Azure SQL directly — it only sends tool calls to the MCP server, and the MCP server handles the database connection.
