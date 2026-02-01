# HAWK MCP Agent - Development Instructions

You are assisting with the **HAWK Local AI Terminal Agent** project. This is an MCP-based system running on Windows with Ollama (Llama 3.1). Follow these instructions precisely.

---

## 🏗️ PROJECT ARCHITECTURE

```
/mcp
├── main.py                   # Entry point (CLI)
├── config.py                 # Central configuration
├── models.py                 # Pydantic data models
├── gateway.py                # FastAPI backend (Web UI)
│
├── core/                     # Agent Brain
│   ├── agent.py              # CLI loop + LLM orchestration
│   ├── intent_router.py      # Fast regex pre-classification
│   ├── orchestrator.py       # Lazy-loading MCP manager
│   └── prompts.py            # System prompts
│
└── servers/                  # MCP Microservices
    ├── file_server.py        # File operations
    ├── app_server.py         # App/URL launching
    ├── system_server.py      # Timers, system stats
    └── db_server.py          # SQLite operations
```

---

## ⚠️ CRITICAL RULES (MCP Protocol)

### 1. NO PRINT STATEMENTS IN SERVERS
```python
# ❌ FORBIDDEN - Breaks JSON-RPC stdio handshake
print("Debug message")

# ✅ CORRECT - Return strings from tools
@mcp.tool()
def my_tool() -> str:
    return "This is the output"
```

### 2. USE sys.executable FOR SUBPROCESS
```python
# ❌ WRONG
params = StdioServerParameters(command="python", args=[script])

# ✅ CORRECT
import sys
params = StdioServerParameters(command=sys.executable, args=[script])
```

### 3. SERVERS MUST END WITH mcp.run()
```python
# Every server file MUST have this at the bottom:
if __name__ == "__main__":
    mcp.run()
```

---

## 📁 FILE ORGANIZATION RULES

### Adding a New MCP Server

1. **Create file in `servers/`** with naming: `{domain}_server.py`
2. **Register in `config.py`**:
```python
SERVERS = {
    "files": SERVERS_DIR / "file_server.py",
    "your_new_server": SERVERS_DIR / "your_server.py",  # Add here
}
```
3. **Map intents in `config.py`**:
```python
INTENT_TO_SERVER = {
    "your_intent": ["your_new_server"],
}
```
4. **Add patterns in `core/intent_router.py`**:
```python
PATTERNS = [
    (r"\byour pattern\b", "your_intent"),
]
```

### Server Template
```python
# servers/example_server.py
"""
Example Server - Brief description.

Tools:
- tool_name: What it does
"""
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ExampleServer")

@mcp.tool()
def tool_name(param: str) -> str:
    """
    Brief description for the LLM.
    
    Args:
        param: What this parameter is
    
    Returns:
        What gets returned
    """
    try:
        result = do_something(param)
        return f"✓ Done: {result}"
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    mcp.run()
```

---

## 🎯 CODING PATTERNS

### Comment Style
**NO inline comments.** Only use:
- Module-level docstrings (file description)
- Function/class docstrings (Args, Returns)

```python
# ❌ WRONG
if name in self.loaded_servers:
    return True  # Already loaded

# ✅ CORRECT  
if name in self.loaded_servers:
    return True
```

### Tool Return Values
Always return strings. Format for consistency:
```python
# Success
return "✓ Action completed"
return f"✓ Created {filename}"

# Error
return f"Error: {description}"

# Data
return f"📊 Results:\n{formatted_data}"
```

### Error Handling
```python
@mcp.tool()
def risky_operation(path: str) -> str:
    try:
        result = do_something(path)
        return f"✓ Done: {result}"
    except FileNotFoundError:
        return f"Error: File not found: {path}"
    except PermissionError:
        return f"Error: Permission denied: {path}"
    except Exception as e:
        return f"Error: {e}"
```

### Path Handling (Windows)
```python
from pathlib import Path

path = Path(user_input)
if path.is_absolute():
    target = path
else:
    target = DEFAULT_DIR / path

target = target.resolve()
```

---

## 🧠 CORE COMPONENTS

### LazyOrchestrator (core/orchestrator.py)
- Manages MCP server connections
- Loads servers ON-DEMAND (not at startup)
- Uses `AsyncExitStack` for lifecycle management
- Thread-safe with `asyncio.Lock`

**Key Methods:**
- `load_server(name)` - Load a single server
- `ensure_servers_loaded(names)` - Load multiple servers
- `call_tool(name, args)` - Execute a tool
- `get_ollama_tools()` - Get tools in Ollama format

### IntentRouter (core/intent_router.py)
- Pre-classifies user input with regex
- Bypasses LLM for simple commands
- Returns `(intent, [server_names])`

**When to add patterns:**
- Command is frequent and unambiguous
- Regex can reliably extract parameters
- False positives are unlikely

### TerminalAgent (core/agent.py)
- Main CLI loop
- Coordinates IntentRouter → Orchestrator → Ollama
- Manages conversation history

---

## 🔧 CONFIGURATION (config.py)

```python
SERVERS = {
    "name": SERVERS_DIR / "name_server.py",
}

INTENT_TO_SERVER = {
    "intent_name": ["server1", "server2"],
    "general": [],
}

MODEL_NAME = "llama3.1"
STARTUP_SERVERS = []
MAX_HISTORY_TURNS = 20
```

---

## ✅ CHECKLIST FOR CHANGES

Before submitting any change:

- [ ] No `print()` in server files (except inside tool return strings)
- [ ] No inline comments (only docstrings)
- [ ] Server ends with `if __name__ == "__main__": mcp.run()`
- [ ] New server registered in `config.py` SERVERS dict
- [ ] New intent mapped in `config.py` INTENT_TO_SERVER
- [ ] Tool has docstring with Args and Returns
- [ ] Error handling with try/except
- [ ] Returns strings (not objects)
- [ ] Uses `Path` for file operations
- [ ] Tested with `python servers/your_server.py` (should hang waiting for input, not crash)

---

## 🧪 TESTING

### Test a Server Individually
```powershell
# Should start and wait (no output = good)
python servers/file_server.py

# If it prints anything or crashes, there's a bug
```

### Test the Full Agent
```powershell
# Interactive mode
python main.py

# Single command
python main.py -c "open chrome"

# Status check
python main.py --status
```

### Common Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| Server crashes on start | `print()` in global scope | Remove print statements |
| "Tool not found" | Server not in config.py | Add to SERVERS dict |
| Tool not called | Intent not mapped | Add to INTENT_TO_SERVER |
| Wrong server loads | Regex too broad | Make pattern more specific |

---

## 📝 COMMIT MESSAGE FORMAT

```
type(scope): brief description

- Detail 1
- Detail 2
```

Types: `feat`, `fix`, `refactor`, `docs`, `test`
Scopes: `core`, `servers`, `config`, `gateway`

Example:
```
feat(servers): add weather_server with forecast tool

- Integrated OpenWeather API
- Added intent patterns for weather queries
- Registered in config.py
```

---

## 🚫 THINGS TO AVOID

1. **Blocking operations in servers** - Use async or threading for long tasks
2. **Large file reads** - Limit file sizes (1MB max recommended)
3. **Hardcoded paths** - Use `Path.home()` or config variables
4. **Direct subprocess without shell=True on Windows** - Some commands need it
5. **Modifying global state** - Servers should be stateless where possible
6. **Infinite loops without exit** - Always have timeout/limit

---

## 📚 QUICK REFERENCE

### Imports for Servers
```python
from mcp.server.fastmcp import FastMCP
from pathlib import Path
import os
```

### Imports for Core
```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from contextlib import AsyncExitStack
import asyncio
import ollama
```

### Pydantic Models (models.py)
```python
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
```
