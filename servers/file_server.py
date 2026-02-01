# servers/file_server.py
# ruff: noqa: BLE001
# pylint: disable=broad-exception-caught
"""
File Server - MCP server for file operations.

Tools:
- list_files: List files in a directory
- create_folder: Create a new folder
- read_file: Read file contents
- write_file: Create or update files
- delete_file: Delete files
- find_file: Search for files by pattern
"""
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("FileManager")

DEFAULT_WORKING_DIR = Path.home() / "dev_project" / "playground"
DEFAULT_WORKING_DIR.mkdir(parents=True, exist_ok=True)

PATH_SHORTCUTS = {
    "desktop": Path.home() / "Desktop",
    "documents": Path.home() / "Documents",
    "downloads": Path.home() / "Downloads",
    "home": Path.home(),
}


def _resolve_path(path: str) -> Path:
    """Resolve a path, expanding shortcuts and using default dir if relative."""
    path_str = path.strip().replace("\\", "/")
    path_lower = path_str.lower()

    if path_lower.startswith("c:/"):
        path_lower = path_lower[3:]
        path_str = path_str[3:]

    for shortcut, target in PATH_SHORTCUTS.items():
        if path_lower.startswith(shortcut):
            remainder = path_str[len(shortcut) :].lstrip("/")
            return target / remainder if remainder else target

    p = Path(path)
    if p.is_absolute():
        return p
    return DEFAULT_WORKING_DIR / p


@mcp.tool()
def list_files(directory: str = "") -> str:
    """
    List files in a directory.

    Args:
        directory: Path - use shortcuts: 'desktop', 'documents', 'downloads', 'home'
                   Example: 'desktop/projects' or absolute path

    Returns:
        List of files and folders
    """
    path = _resolve_path(directory) if directory else DEFAULT_WORKING_DIR

    if not path.exists():
        return f"Error: Directory not found: {path}"

    if not path.is_dir():
        return f"Error: Not a directory: {path}"

    try:
        items = []
        for item in sorted(path.iterdir()):
            prefix = "📁 " if item.is_dir() else "📄 "
            items.append(f"{prefix}{item.name}")

        if not items:
            return f"(empty directory: {path})"

        return f"Contents of {path}:\n" + "\n".join(items)
    except PermissionError:
        return f"Error: Permission denied: {path}"
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def create_folder(folder_path: str) -> str:
    """
    Create a new folder/directory.

    Args:
        folder_path: Path - use shortcuts: 'desktop/foldername', 'documents/foldername'
                     Example: 'desktop/workout' creates folder on Desktop

    Returns:
        Success message or error
    """
    path = _resolve_path(folder_path)

    if path.exists():
        return f"Error: Folder already exists: {path}"

    try:
        path.mkdir(parents=True, exist_ok=False)
        return f"✓ Created folder: {path}"
    except PermissionError:
        return f"Error: Permission denied: {path}"
    except Exception as e:
        return f"Error creating folder: {e}"


@mcp.tool()
def read_file(filepath: str) -> str:
    """
    Read the contents of a file.

    Args:
        filepath: Path to the file

    Returns:
        File contents or error message
    """
    path = _resolve_path(filepath)

    if not path.exists():
        return f"Error: File not found: {path}"

    if not path.is_file():
        return f"Error: Not a file: {path}"

    try:
        # Check file size (limit to 1MB for safety)
        size = path.stat().st_size
        if size > 1024 * 1024:
            return f"Error: File too large ({size / 1024:.1f}KB). Max 1MB."

        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return f"Error: Cannot read binary file as text: {path}"
    except Exception as e:
        return f"Error reading file: {e}"


@mcp.tool()
def write_file(filepath: str, content: str) -> str:
    """
    Create or overwrite a file with new content.

    Args:
        filepath: Path to the file
        content: Content to write

    Returns:
        Success or error message
    """
    path = _resolve_path(filepath)

    try:
        # Create parent directories if needed
        path.parent.mkdir(parents=True, exist_ok=True)

        path.write_text(content, encoding="utf-8")
        return f"✓ Wrote {len(content)} chars to {path}"
    except Exception as e:
        return f"Error writing file: {e}"


@mcp.tool()
def delete_file(filepath: str) -> str:
    """
    Delete a file.

    Args:
        filepath: Path to the file to delete

    Returns:
        Success or error message
    """
    path = _resolve_path(filepath)

    if not path.exists():
        return f"Error: File not found: {path}"

    if path.is_dir():
        return "Error: Cannot delete directory with this tool. Use with caution."

    try:
        path.unlink()
        return f"✓ Deleted: {path}"
    except Exception as e:
        return f"Error deleting file: {e}"


@mcp.tool()
def find_file(pattern: str, directory: str = "") -> str:
    """
    Search for files matching a pattern.

    Args:
        pattern: Glob pattern (e.g., '*.txt', '*report*', '*planning*')
        directory: Where to search - use shortcuts: 'documents', 'desktop', 'downloads'
                   Example: find_file("*planning*", "documents")

    Returns:
        List of matching files
    """
    search_dir = _resolve_path(directory) if directory else DEFAULT_WORKING_DIR

    if not search_dir.exists():
        return f"Error: Directory not found: {search_dir}"

    try:
        matches = list(search_dir.rglob(pattern))[:50]  # Limit results

        if not matches:
            return f"No files matching '{pattern}' in {search_dir}"

        result = [f"Found {len(matches)} file(s) matching '{pattern}':"]
        for m in matches:
            result.append(f"  📄 {m}")

        return "\n".join(result)
    except Exception as e:
        return f"Error searching: {e}"


if __name__ == "__main__":
    mcp.run()
