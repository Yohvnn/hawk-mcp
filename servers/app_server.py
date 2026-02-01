# servers/app_server.py
# ruff: noqa: BLE001
# pylint: disable=broad-exception-caught
"""
App Server - MCP server for launching applications and opening URLs.

Tools:
- open_app: Launch applications by name
- open_url: Open URLs in the default browser
- close_app: Close running applications (optional, dangerous)
"""
import os
import subprocess
import webbrowser
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("AppController")

APP_REGISTRY = {
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "firefox": r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "browser": "start",
    "code": "code",
    "vscode": "code",
    "terminal": "wt",
    "powershell": "powershell",
    "cmd": "cmd",
    "notepad": "notepad",
    "explorer": "explorer",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
    "discord": r"%LOCALAPPDATA%\Discord\Update.exe --processStart Discord.exe",
    "slack": r"%LOCALAPPDATA%\slack\slack.exe",
    "teams": r"%LOCALAPPDATA%\Microsoft\Teams\current\Teams.exe",
    "spotify": r"%APPDATA%\Spotify\Spotify.exe",
    "vlc": r"C:\Program Files\VideoLAN\VLC\vlc.exe",
}


def _app_exists(cmd: str) -> bool:
    """Check if an application or command exists on the system."""
    expanded = os.path.expandvars(cmd)

    if os.path.isfile(expanded):
        return True

    base_cmd = cmd.split()[0] if " " in cmd else cmd

    if base_cmd in ["start", "cmd", "powershell", "notepad", "explorer"]:
        return True

    try:
        result = subprocess.run(
            ["where", base_cmd], capture_output=True, text=True, timeout=5, check=False
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@mcp.tool()
def open_app(app_name: str) -> str:
    """
    Open an application by name.

    Args:
        app_name: The name of the application (e.g., 'chrome', 'vscode', 'notepad')

    Returns:
        Success or error message
    """
    app_name_lower = app_name.lower().strip()

    if app_name_lower in APP_REGISTRY:
        cmd = APP_REGISTRY[app_name_lower]
        expanded_cmd = os.path.expandvars(cmd)
    else:
        if not _app_exists(app_name_lower):
            known_apps = ", ".join(sorted(APP_REGISTRY.keys()))
            return f"Error: Application '{app_name}' not found on this system. Known apps: {known_apps}"
        cmd = app_name_lower
        expanded_cmd = cmd

    if app_name_lower in APP_REGISTRY and not _app_exists(cmd):
        return f"Error: '{app_name}' is registered but not installed at expected location. Check if it's installed."

    try:
        if expanded_cmd.startswith("start ") or " " not in expanded_cmd:
            subprocess.Popen(
                expanded_cmd,
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            subprocess.Popen(
                expanded_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        return f"✓ Opened {app_name}"
    except FileNotFoundError:
        return f"Error: Could not find '{app_name}'. It may not be installed."
    except Exception as e:
        return f"Error opening {app_name}: {str(e)}"


@mcp.tool()
def list_known_apps() -> str:
    """
    List all applications that HAWK knows how to open.

    Returns:
        List of registered application names
    """
    apps = sorted(APP_REGISTRY.keys())
    return "Known applications:\n" + "\n".join(f"• {app}" for app in apps)


@mcp.tool()
def open_file(filepath: str, app: str = "") -> str:
    """
    Open a file with the default application or a specific app.

    Args:
        filepath: Full path to the file to open
        app: Optional - specific app to use (e.g., 'firefox', 'chrome', 'notepad')
             If empty, uses system default app for the file type

    Returns:
        Success or error message
    """
    from pathlib import Path

    path = Path(filepath)
    if not path.exists():
        return f"Error: File not found: {filepath}"

    try:
        if app:
            app_lower = app.lower().strip()
            if app_lower in APP_REGISTRY:
                app_cmd = APP_REGISTRY[app_lower]
                if app_lower in ["firefox", "chrome", "edge", "brave"]:
                    file_url = path.as_uri()
                    subprocess.Popen(
                        [os.path.expandvars(app_cmd), file_url], shell=False
                    )
                else:
                    subprocess.Popen(
                        [os.path.expandvars(app_cmd), str(path)], shell=False
                    )
            else:
                subprocess.Popen([app, str(path)], shell=True)
        else:
            os.startfile(str(path))

        return f"✓ Opened: {path.name}" + (f" with {app}" if app else "")
    except Exception as e:
        return f"Error opening file: {e}"


@mcp.tool()
def open_url(url: str) -> str:
    """
    Open a URL in the default web browser.

    Args:
        url: The URL to open (e.g., 'https://github.com')

    Returns:
        Success or error message
    """
    if not url.startswith(("http://", "https://", "file://")):
        url = "https://" + url

    try:
        webbrowser.open(url)
        return f"Opened {url}"
    except Exception as e:
        return f"Error opening URL: {str(e)}"


@mcp.tool()
def list_running_apps() -> str:
    """
    List currently running applications.

    Returns:
        List of running process names
    """
    try:
        result = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            check=False,
        )
        lines = result.stdout.strip().split("\n")
        apps = set()
        for line in lines[:50]:
            parts = line.split(",")
            if parts:
                name = parts[0].strip('"')
                if not name.lower().endswith("svchost.exe"):
                    apps.add(name)
        return "\n".join(sorted(apps)[:30])
    except Exception as e:
        return f"Error: {str(e)}"


if __name__ == "__main__":
    mcp.run()
