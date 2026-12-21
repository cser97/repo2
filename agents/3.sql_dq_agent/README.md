# Azure SQL DQ Agent — MCP Server Examples

This folder contains **simple reference files** (not a live deployment or GitHub Actions setup) showing how to connect a **VS Code / GitHub Copilot agent** to **Azure SQL Database** using an **MCP (Model Context Protocol) server**.

> **Non-production reference:** Never commit real passwords or connection strings to Git. If you place a real connection string in `.vscode/mcp.json` locally, add `.vscode/mcp.json` to `.gitignore` (or keep it in your user-level VS Code settings).

## Files

1. [`1.sql_dq_agent.md`](1.sql_dq_agent.md) — Azure SQL Database Data Quality AI Agent architecture, simple local MCP guide, autonomous loop, and example task.
2. [`2.mcp.json`](2.mcp.json) — Example **local** VS Code MCP server config template using simple placeholders.
3. [`3.remote_mcp_guide.md`](3.remote_mcp_guide.md) — Explanation of hosting the MCP server **online on Azure** (Container Apps / App Service).
4. [`4.remote_mcp.json`](4.remote_mcp.json) — Example **remote** VS Code MCP server config template using an HTTPS URL.

## Local vs. Remote Hosting

| Mode | Where the MCP server runs | What you put in `.vscode/mcp.json` | Best for |
| --- | --- | --- | --- |
| **Local (`stdio`)** | On your own machine, started and stopped by VS Code | `"command"` + `"args"` + `"env"` (`SQL_CONNECTION_STRING`) | Solo dev work — zero hosting cost or setup |
| **Remote (HTTP/SSE)** | Hosted on Azure (e.g., Container Apps or App Service) | `"type": "http"` + `"url": "https://<your-app>/mcp"` | Sharing one server across a team, or reaching a private Azure SQL DB inside a VNet |

In both modes, VS Code **never** queries Azure SQL directly — it only sends tool calls to the MCP server, and the MCP server handles the database connection.
