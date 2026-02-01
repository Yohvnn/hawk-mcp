# servers/system_server.py
# ruff: noqa: BLE001
# pylint: disable=broad-exception-caught
"""
System Server - MCP server for system operations.

Tools:
- check_resources: CPU, RAM, GPU stats
- set_timer: Countdown timers
- find_large_files: Disk space analysis
- get_system_info: OS and hardware info
"""
import os
import threading
import time
import psutil
import GPUtil
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("SystemController")

active_timers = {}


@mcp.tool()
def check_resources() -> str:
    """
    Check current CPU, RAM, and GPU usage.

    Returns:
        Formatted string with system resource usage
    """
    cpu_percent = psutil.cpu_percent(interval=0.5)
    cpu_count = psutil.cpu_count()

    ram = psutil.virtual_memory()
    ram_used_gb = ram.used / (1024**3)
    ram_total_gb = ram.total / (1024**3)

    gpus = GPUtil.getGPUs()
    if gpus:
        gpu = gpus[0]
        gpu_info = f"{gpu.name}\n   Load: {gpu.load * 100:.0f}%\n   Memory: {gpu.memoryUsed:.0f}MB / {gpu.memoryTotal:.0f}MB\n   Temp: {gpu.temperature}°C"
    else:
        gpu_info = "No GPU detected"

    disk = psutil.disk_usage("/")
    disk_used_gb = disk.used / (1024**3)
    disk_total_gb = disk.total / (1024**3)

    return f"""📊 System Resources
─────────────────────
CPU: {cpu_percent}% ({cpu_count} cores)
RAM: {ram.percent}% ({ram_used_gb:.1f} / {ram_total_gb:.1f} GB)
Disk: {disk.percent}% ({disk_used_gb:.0f} / {disk_total_gb:.0f} GB)
GPU: {gpu_info}"""


@mcp.tool()
def set_timer(seconds: int, label: str = "Timer") -> str:
    """
    Set a countdown timer that will notify when complete.

    Args:
        seconds: Duration in seconds
        label: Optional label for the timer

    Returns:
        Confirmation message
    """
    if seconds <= 0:
        return "Error: Duration must be positive"

    if seconds > 86400:
        return "Error: Maximum timer duration is 24 hours"

    def timer_thread():
        time.sleep(seconds)
        try:
            from ctypes import windll

            windll.user32.MessageBoxW(0, f"⏰ {label} complete!", "Timer", 0x40)
        except (ImportError, OSError, AttributeError):
            pass

        if label in active_timers:
            del active_timers[label]

    if seconds >= 3600:
        duration_str = f"{seconds // 3600}h {(seconds % 3600) // 60}m"
    elif seconds >= 60:
        duration_str = f"{seconds // 60}m {seconds % 60}s"
    else:
        duration_str = f"{seconds}s"

    thread = threading.Thread(target=timer_thread, daemon=True)
    thread.start()
    active_timers[label] = {"seconds": seconds, "started": time.time()}

    return f"⏱️ Timer '{label}' set for {duration_str}"


@mcp.tool()
def list_timers() -> str:
    """
    List all active timers.

    Returns:
        List of active timers with remaining time
    """
    if not active_timers:
        return "No active timers"

    result = []
    current = time.time()
    for label, info in active_timers.items():
        elapsed = current - info["started"]
        remaining = max(0, info["seconds"] - elapsed)
        mins, secs = divmod(int(remaining), 60)
        result.append(f"• {label}: {mins}m {secs}s remaining")

    return "\n".join(result)


@mcp.tool()
def find_large_files(directory: str, min_size_mb: int = 100) -> str:
    """
    Find files larger than the specified size.

    Args:
        directory: The directory to search
        min_size_mb: Minimum file size in MB (default: 100)

    Returns:
        List of large files with sizes
    """
    if not os.path.exists(directory):
        return f"Error: Directory not found: {directory}"

    min_size_bytes = min_size_mb * 1024 * 1024
    large_files = []

    try:
        for root, _, files in os.walk(directory):
            for name in files:
                filepath = os.path.join(root, name)
                try:
                    size = os.path.getsize(filepath)
                    if size > min_size_bytes:
                        size_mb = size / (1024 * 1024)
                        large_files.append((filepath, size_mb))
                except (OSError, PermissionError):
                    continue
    except PermissionError:
        return f"Error: Permission denied for {directory}"

    if not large_files:
        return f"No files larger than {min_size_mb}MB found in {directory}"

    large_files.sort(key=lambda x: x[1], reverse=True)

    result = [f"📁 Files larger than {min_size_mb}MB in {directory}:"]
    for filepath, size_mb in large_files[:20]:
        if size_mb >= 1024:
            size_str = f"{size_mb / 1024:.1f} GB"
        else:
            size_str = f"{size_mb:.0f} MB"
        result.append(f"  • {size_str}: {filepath}")

    if len(large_files) > 20:
        result.append(f"  ... and {len(large_files) - 20} more files")

    return "\n".join(result)


@mcp.tool()
def get_system_info() -> str:
    """
    Get detailed system information.

    Returns:
        OS, CPU, RAM, and other system details
    """
    import platform

    # CPU info
    cpu_freq = psutil.cpu_freq()
    freq_str = f"{cpu_freq.current:.0f}MHz" if cpu_freq else "N/A"

    # Boot time
    boot_time = psutil.boot_time()
    uptime_seconds = time.time() - boot_time
    uptime_hours = uptime_seconds / 3600

    return f"""💻 System Information
─────────────────────
OS: {platform.system()} {platform.release()}
Version: {platform.version()}
Machine: {platform.machine()}
Processor: {platform.processor()}
CPU Cores: {psutil.cpu_count(logical=False)} physical, {psutil.cpu_count()} logical
CPU Frequency: {freq_str}
RAM: {psutil.virtual_memory().total / (1024**3):.1f} GB
Uptime: {uptime_hours:.1f} hours"""


if __name__ == "__main__":
    mcp.run()
