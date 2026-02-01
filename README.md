# 🦅 HAWK - Local AI Terminal Agent

A powerful local AI orchestrator using **MCP (Model Context Protocol)** and **Ollama**. HAWK runs entirely offline on your machine, providing a terminal-based assistant that can control your system, manage files, launch apps, and more.

![Python](https://img.shields.io/badge/Python-3.12+-blue)
![MCP](https://img.shields.io/badge/MCP-Protocol-green)
![Ollama](https://img.shields.io/badge/Ollama-Llama%203.1-purple)
![Windows](https://img.shields.io/badge/Platform-Windows-lightgrey)


![Hawk MCP](docs/screenshots/hawk-mcp.png)

---

## ✨ Features

- 🚀 **Fast Startup** - Lazy-loading architecture, servers spawn on-demand
- 🔌 **Modular Plugins** - Each capability is an isolated MCP microservice
- 🧠 **Smart Routing** - Simple commands bypass the LLM for instant execution
- 🔒 **Fully Offline** - No cloud dependencies, runs locally with Ollama
- ⚡ **Efficient** - Regex-based intent detection for common commands

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        HAWK Terminal                         │
│                         (main.py)                            │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                      Core Agent Brain                        │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────────┐   │
│  │IntentRouter │→ │ Orchestrator │→ │ Ollama (Llama3.1) │   │
│  │  (regex)    │  │ (lazy-load)  │  │   (tool calls)    │   │
│  └─────────────┘  └──────────────┘  └───────────────────┘   │
└─────────────────────────┬───────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                 ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ File Server  │  │  App Server  │  │System Server │  ...
│  (CRUD ops)  │  │ (launch apps)│  │  (timers)    │
└──────────────┘  └──────────────┘  └──────────────┘
```

---

## 📦 Installation

### Prerequisites

- **Python 3.12+**
- **Ollama** with `llama3.1` model installed
- **Windows 10/11** (primary target, adaptable for other OS)

### Setup

```powershell
# Clone the repository
git clone https://github.com/yourusername/hawk-mcp.git
cd hawk-mcp

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate

# Install dependencies
pip install -r requirements.txt

# Ensure Ollama has the model
ollama pull llama3.1
```

---

## 🚀 Usage

### Interactive Mode
```powershell
python main.py
```

```
╔═══════════════════════════════════════════╗
║           🦅 HAWK Terminal                ║
║       Local AI Orchestrator v1.0          ║
╚═══════════════════════════════════════════╝

🦅 HAWK Online. Type 'quit' to exit.

> open chrome
✓ Opened chrome

> what's my cpu usage?
🔧 check_resources...
📊 System Resources
─────────────────────
CPU: 23% (16 cores)
RAM: 45% (14.2 / 32.0 GB)
GPU: NVIDIA RTX 4070 - Load: 5%

> timer 5 minutes
✓ Timer 'Timer' set for 5m 0s

> quit
👋 Goodbye!
```

### Single Command Mode
```powershell
# Execute one command and exit
python main.py -c "open chrome"

# Check system status
python main.py --status
```

### Built-in Commands

| Command | Description |
|---------|-------------|
| `status` | Show loaded servers and tools |
| `clear` | Clear conversation history |
| `quit` / `exit` | Exit the terminal |

---

## 🔌 Available Servers

### 📁 File Server (`servers/file_server.py`)
| Tool | Description |
|------|-------------|
| `list_files` | List directory contents |
| `read_file` | Read file contents |
| `write_file` | Create/update files |
| `delete_file` | Delete files |
| `find_file` | Search for files by pattern |

### 🚀 App Server (`servers/app_server.py`)
| Tool | Description |
|------|-------------|
| `open_app` | Launch applications (chrome, vscode, etc.) |
| `open_url` | Open URLs in browser |
| `list_running_apps` | Show running processes |

### ⚙️ System Server (`servers/system_server.py`)
| Tool | Description |
|------|-------------|
| `check_resources` | CPU, RAM, GPU stats |
| `set_timer` | Set countdown timers |
| `list_timers` | Show active timers |
| `find_large_files` | Find files by size |
| `get_system_info` | OS and hardware info |

### 🗄️ Database Server (`servers/db_server.py`)
| Tool | Description |
|------|-------------|
| `create_database` | Create SQLite database |
| `list_tables` | List database tables |
| `get_schema` | Get table structure |
| `query_data` | Run SELECT queries |
| `modify_data` | Run INSERT/UPDATE/DELETE |

---

## ➕ Adding New Servers

### 1. Create the server file

```python
# servers/weather_server.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("WeatherServer")

@mcp.tool()
def get_weather(city: str) -> str:
    """Get current weather for a city."""
    try:
        # Your implementation
        return f"✓ Weather in {city}: 72°F, Sunny"
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    mcp.run()
```

### 2. Register in config.py

```python
SERVERS = {
    # ... existing servers ...
    "weather": SERVERS_DIR / "weather_server.py",
}

INTENT_TO_SERVER = {
    # ... existing intents ...
    "weather": ["weather"],
}
```

### 3. (Optional) Add fast patterns

```python
# core/intent_router.py
PATTERNS = [
    # ... existing patterns ...
    (r"\b(weather|forecast|temperature)\s+(in|for)?\s*\w+", "weather"),
]
```

---

## ⚙️ Configuration

Edit `config.py` to customize:

```python
# Model settings
MODEL_NAME = "llama3.1"           # Ollama model to use

# Performance tuning
STARTUP_SERVERS = []              # Pre-load these servers (empty = lazy all)
MAX_HISTORY_TURNS = 20            # Conversation history limit

# Paths
SERVERS_DIR = BASE_DIR / "servers"
```

---

## 📁 Project Structure

```
/mcp
├── main.py                   # 🚀 Entry point (CLI)
├── config.py                 # ⚙️ Central configuration
├── models.py                 # 📦 Pydantic data models
├── gateway.py                # 🌐 FastAPI backend (Web UI)
├── requirements.txt          # 📋 Dependencies
│
├── core/                     # 🧠 Agent Brain
│   ├── agent.py              # Main CLI loop
│   ├── intent_router.py      # Fast regex classification
│   ├── orchestrator.py       # Lazy MCP server manager
│   └── prompts.py            # System prompts
│
├── servers/                  # 🔌 MCP Microservices
│   ├── file_server.py        # File operations
│   ├── app_server.py         # App launching
│   ├── system_server.py      # System utilities
│   └── db_server.py          # Database operations
│
└── .github/
    ├── copilot-instructions.md    # AI coding guidelines
    └── agents/
        ├── hawk.instructions.md   # Full dev instructions
        └── architect.agent.md     # Architecture decisions
```

---

## 🔧 Development

### Testing a Server

```powershell
# Should start and wait (no output = good)
python servers/file_server.py

# If it crashes, there's likely a print() statement
```

### Running Tests

```powershell
python main.py --status        # Check server loading
python main.py -c "open chrome"  # Test single command
```

### Critical Rules

1. **NO `print()` in servers** - Breaks JSON-RPC stdio protocol
2. **Always end servers with** `if __name__ == "__main__": mcp.run()`
3. **Use `sys.executable`** for subprocess spawning
4. **Return strings from tools** - Not objects or None

---

## 🌐 Web API (Optional)

HAWK includes a FastAPI backend for web integration:

```powershell
uvicorn gateway:app --reload
```

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | System health check |
| POST | `/chat` | Send messages to HAWK |

### Example Request

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "open chrome"}]}'
```

---

## 🚀 Auto-Start on Boot

### Option 1: Startup Folder

1. Create a shortcut to `main.py`
2. Press `Win+R`, type `shell:startup`
3. Move the shortcut there

### Option 2: Task Scheduler

1. Open Task Scheduler
2. Create Basic Task → "HAWK Terminal"
3. Trigger: "At startup"
4. Action: Start a program
   - Program: `C:\path\to\.venv\Scripts\python.exe`
   - Arguments: `C:\path\to\main.py`

---

## 📄 License

MIT License - See [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

1. Read `.github/agents/hawk.instructions.md` for coding guidelines
2. Follow the server template pattern
3. Test your server individually before integration
4. Submit a PR with clear description

---

## 🙏 Acknowledgments

- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) - The protocol powering server communication
- [Ollama](https://ollama.ai/) - Local LLM inference
- [FastMCP](https://github.com/jlowin/fastmcp) - Python MCP SDK

---

<p align="center">
  Built with 🦅 by the HAWK team
</p>
