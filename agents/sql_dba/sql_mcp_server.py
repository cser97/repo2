"""Minimal example Azure SQL DQ MCP server for SQL DBA workflows.

Requires:
    pip install mcp pyodbc
"""

import os
import pyodbc
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("azure-sql-dba")

# Allowlist permitted (table, column) pairs to prevent SQL injection.
ALLOWED_COLUMNS = {
    ("dbo.dim_customer", "customer_id"),
}


@mcp.tool()
def check_duplicates(table: str, column: str) -> str:
    """Count duplicate values in an allowlisted table and column."""
    if (table, column) not in ALLOWED_COLUMNS:
        raise ValueError(f"Table/column not allowlisted: {table}.{column}")

    conn_str = os.environ["SQL_CONNECTION_STRING"]
    with pyodbc.connect(conn_str) as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT {column}, COUNT(*) AS cnt "
            f"FROM {table} "
            f"GROUP BY {column} "
            f"HAVING COUNT(*) > 1"
        )
        rows = cur.fetchall()
    return str(rows)


if __name__ == "__main__":
    mcp.run()
