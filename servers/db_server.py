# servers/db_server.py
# ruff: noqa: BLE001
# pylint: disable=broad-exception-caught
"""
Database Server - MCP server for SQLite operations.

Tools:
- create_database: Initialize a new SQLite database
- list_tables: List all tables in a database
- get_schema: Get table structure
- query_data: Run SELECT queries
- modify_data: Run INSERT/UPDATE/DELETE/CREATE queries
"""
import sqlite3
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("DatabaseServer")

DB_DIR = Path.home() / "dev_project" / "databases"
DB_DIR.mkdir(parents=True, exist_ok=True)

CURRENT_DB = DB_DIR / "default.db"


def _get_db_path(db_name: str = "") -> Path:
    """Resolve database path."""
    if not db_name:
        return CURRENT_DB
    if Path(db_name).is_absolute():
        return Path(db_name)
    return DB_DIR / (db_name if db_name.endswith(".db") else f"{db_name}.db")


def _get_connection(db_path: Path):
    """Get a database connection."""
    return sqlite3.connect(str(db_path))


@mcp.tool()
def create_database(db_name: str) -> str:
    """
    Create a new SQLite database.

    Args:
        db_name: Name for the database (e.g., 'myapp' -> myapp.db)

    Returns:
        Success message with database path
    """
    db_path = _get_db_path(db_name)

    try:
        conn = sqlite3.connect(str(db_path))
        conn.close()
        return f"✓ Created database: {db_path}"
    except Exception as e:
        return f"Error creating database: {e}"


@mcp.tool()
def list_tables(db_name: str = "") -> str:
    """
    List all tables in a database and show database location.

    Args:
        db_name: Database name (default: current database)

    Returns:
        List of table names with database path
    """
    db_path = _get_db_path(db_name)

    if not db_path.exists():
        return f"Error: Database not found: {db_path}"

    try:
        with _get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"
            )
            tables = cursor.fetchall()

            if not tables:
                return f"No tables in {db_path}"

            return f"Database: {db_path}\nTables:\n" + "\n".join(
                f"  • {t[0]}" for t in tables
            )
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def get_schema(table_name: str, db_name: str = "") -> str:
    """
    Get the structure (columns) of a table.

    Args:
        table_name: Name of the table
        db_name: Database name (default: current database)

    Returns:
        Table schema with column names and types
    """
    db_path = _get_db_path(db_name)

    if not db_path.exists():
        return f"Error: Database not found: {db_path}"

    try:
        with _get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns = cursor.fetchall()

            if not columns:
                return f"Table '{table_name}' not found"

            result = [f"Schema for '{table_name}':"]
            for col in columns:
                pk = " [PK]" if col[5] else ""
                null = " NOT NULL" if col[3] else ""
                result.append(f"  • {col[1]}: {col[2]}{null}{pk}")

            return "\n".join(result)
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def query_data(sql: str, db_name: str = "") -> str:
    """
    Run a read-only SQL query (SELECT).

    Args:
        sql: The SQL SELECT query
        db_name: Database name (default: current database)

    Returns:
        Query results
    """
    db_path = _get_db_path(db_name)

    if not db_path.exists():
        return f"Error: Database not found: {db_path}"

    # Basic safety check
    sql_upper = sql.strip().upper()
    if not sql_upper.startswith("SELECT") and not sql_upper.startswith("PRAGMA"):
        return "Error: Only SELECT queries allowed. Use modify_data for changes."

    try:
        with _get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            results = cursor.fetchall()

            if not results:
                return "No results"

            columns = [desc[0] for desc in cursor.description]

            output = [" | ".join(columns)]
            output.append("-" * len(output[0]))
            for row in results[:100]:
                output.append(" | ".join(str(v) for v in row))

            if len(results) > 100:
                output.append(f"... and {len(results) - 100} more rows")

            return "\n".join(output)
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def modify_data(sql: str, db_name: str = "") -> str:
    """
    Run a modification SQL query (INSERT, UPDATE, DELETE, CREATE TABLE, etc.).

    Args:
        sql: The SQL modification query
        db_name: Database name (default: current database)

    Returns:
        Success message with affected rows
    """
    db_path = _get_db_path(db_name)

    try:
        with _get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            conn.commit()

            affected = cursor.rowcount
            if affected >= 0:
                return f"✓ Success: {affected} row(s) affected"
            return "✓ Success"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def list_databases() -> str:
    """
    List all databases in the database directory.

    Returns:
        List of database files
    """
    try:
        dbs = list(DB_DIR.glob("*.db"))

        if not dbs:
            return f"No databases in {DB_DIR}"

        result = [f"Databases in {DB_DIR}:"]
        for db in sorted(dbs):
            size = db.stat().st_size / 1024  # KB
            result.append(f"  • {db.name} ({size:.1f} KB)")

        return "\n".join(result)
    except Exception as e:
        return f"Error: {e}"


if __name__ == "__main__":
    mcp.run()
