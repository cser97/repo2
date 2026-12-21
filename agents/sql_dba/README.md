# SQL DBA — Azure SQL MCP Server Example

This folder contains **example / reference files** showing how to connect an AI Coding Agent in VS Code to **Azure SQL Database** using an **MCP (Model Context Protocol) server** (see [3.sql_dq_agent.md](../3.sql_dq_agent.md)).

> These are reference examples only — copy `mcp.json` to `.vscode/mcp.json` if you want VS Code to load it in a real project.

## Files

- [`mcp.json`](mcp.json) — Example VS Code MCP server configuration (uses placeholders, no hardcoded secrets).
- [`sql_mcp_server.py`](sql_mcp_server.py) — Minimal Python `FastMCP` + `pyodbc` server exposing an allowlisted `check_duplicates` tool.

## Local vs. Remote Hosting

| Mode | Where the MCP server runs | What you put in `.vscode/mcp.json` | Best for |
| --- | --- | --- | --- |
| **Local (`stdio`)** | On your own machine as a background process started and stopped by VS Code | `"command"` + `"args"` + `"env"` (`SQL_CONNECTION_STRING`) | Solo dev work — zero hosting cost or setup |
| **Remote (HTTP/SSE)** | Hosted on Azure (e.g., Container Apps or App Service) | `"type": "http"` + `"url": "https://<your-app>/mcp"` | Sharing one server across a team, or reaching a private Azure SQL DB inside a VNet with Managed Identity |

In both modes, VS Code **never** queries Azure SQL directly — it only sends tool calls to the MCP server, and the MCP server handles the database connection.
