"""LangChain tools for the game analyst agent: SQL execution + schema introspection."""

from __future__ import annotations

import duckdb
from langchain_core.tools import tool

from player_pulse.config import DUCKDB_PATH


def _get_conn() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(DUCKDB_PATH), read_only=True)


@tool
def list_tables() -> str:
    """List all available tables in the analytics warehouse."""
    conn = _get_conn()
    try:
        rows = conn.execute("""
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
            ORDER BY table_schema, table_name
        """).fetchall()
        if not rows:
            return "No tables found in warehouse."
        return "\n".join(f"{schema}.{name}" for schema, name in rows)
    except Exception as e:
        return f"Error listing tables: {e}"
    finally:
        conn.close()


@tool
def describe_table(table_name: str) -> str:
    """Describe the schema of a specific table.

    Args:
        table_name: Table name, optionally schema-qualified (e.g. 'main.dim_players')
    """
    conn = _get_conn()
    try:
        rows = conn.execute(f"DESCRIBE {table_name}").fetchall()
        if not rows:
            return f"Table '{table_name}' not found or has no columns."
        lines = [f"{'Column':<30} {'Type':<20} {'Nullable'}"]
        lines.append("-" * 60)
        for row in rows:
            lines.append(f"{str(row[0]):<30} {str(row[1]):<20} {str(row[2])}")
        return "\n".join(lines)
    except Exception as e:
        return f"Error describing table '{table_name}': {e}"
    finally:
        conn.close()


@tool
def run_sql(query: str) -> str:
    """Run a read-only SQL query against the analytics warehouse and return results.

    Args:
        query: A SELECT statement to run. INSERT/UPDATE/DELETE/DROP are not allowed.
    """
    query_stripped = query.strip().upper()
    forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE"]
    for kw in forbidden:
        if query_stripped.startswith(kw):
            return "Error: write operations are not allowed. Only SELECT queries are permitted."

    conn = _get_conn()
    try:
        result = conn.execute(query)
        rows = result.fetchall()
        columns = [desc[0] for desc in result.description] if result.description else []

        if not rows:
            return "Query returned no results."

        # format as a readable table (max 50 rows)
        header = " | ".join(f"{c:<20}" for c in columns)
        separator = "-" * len(header)
        lines = [header, separator]
        for row in rows[:50]:
            lines.append(" | ".join(f"{str(v):<20}" for v in row))

        if len(rows) > 50:
            lines.append(f"... ({len(rows) - 50} more rows truncated)")

        lines.append(f"\n[{len(rows)} row(s) returned]")
        return "\n".join(lines)
    except Exception as e:
        return f"SQL error: {e}"
    finally:
        conn.close()


ALL_TOOLS = [list_tables, describe_table, run_sql]
