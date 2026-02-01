# config.py
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent.resolve()
SERVERS_DIR = BASE_DIR / "servers"

SERVERS = {
    "files": SERVERS_DIR / "file_server.py",
    "apps": SERVERS_DIR / "app_server.py",
    "system": SERVERS_DIR / "system_server.py",
    "db": SERVERS_DIR / "db_server.py",
    "web": SERVERS_DIR / "web_server.py",
}

INTENT_TO_SERVER = {
    "file_operation": ["files"],
    "open_app": ["apps"],
    "open_url": ["apps"],
    "timer": ["system"],
    "system_info": ["system"],
    "database": ["db"],
    "weather": ["web"],
    "news": ["web"],
    "date_info": ["web"],
    "general": [],
}

# MODEL_NAME = "llama3.1"
MODEL_NAME = "qwen2.5:14b"
PYTHON_PATH = sys.executable

STARTUP_SERVERS = []
MAX_HISTORY_TURNS = 20
