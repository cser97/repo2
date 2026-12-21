# Azure Data Factory Copilot Agent — MCP Server Examples

This folder contains **simple reference files** (not a live deployment or GitHub Actions setup) showing how to connect a **VS Code / GitHub Copilot agent** to **Azure Data Factory & Azure DevOps** using an **MCP (Model Context Protocol) server**.

> **Non-production reference:** Never commit real tokens or credentials to Git. If you place real values in `.vscode/mcp.json` locally, add `.vscode/mcp.json` to `.gitignore` (or keep it in your user-level VS Code settings).

## Files

1. [`1.adf_cicd_agent.md`](1.adf_cicd_agent.md) — Azure Data Factory CI/CD AI Agent architecture, simple local MCP guide, autonomous loop, and example task.
2. [`2.mcp.json`](2.mcp.json) — Example **local** VS Code MCP server config template using simple placeholders.
3. [`3.remote_mcp_guide.md`](3.remote_mcp_guide.md) — Explanation of hosting the MCP server **online on Azure** (Container Apps / App Service).
4. [`4.remote_mcp.json`](4.remote_mcp.json) — Example **remote** VS Code MCP server config template using an HTTPS URL.

## Local vs. Remote Hosting

| Mode | Where the MCP server runs | What you put in `.vscode/mcp.json` | Best for |
| --- | --- | --- | --- |
| **Local (`stdio`)** | On your own machine, started and stopped by VS Code | `"command"` + `"args"` + `"env"` (org, PAT, subscription) | Solo dev work — zero hosting cost or setup |
| **Remote (HTTP/SSE)** | Hosted on Azure (e.g., Container Apps or App Service) | `"type": "http"` + `"url": "https://<your-app>/mcp"` | Sharing one server across a team without tokens on laptops |

In both modes, VS Code **never** touches Azure DevOps or ADF directly inside Copilot — it sends tool calls to the MCP server, and the MCP server handles the connection.
