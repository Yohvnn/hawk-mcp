# Copilot Instructions for HAWK MCP Project

## Project Overview
Local AI Terminal Agent using MCP (Model Context Protocol) + Ollama (Llama 3.1).
Runs on Windows. Python 3.12+.

## Critical Constraints

### MCP Servers (files in `servers/`)
1. **NO print() statements** - Breaks JSON-RPC stdio. Return strings from tools only.
2. **Must end with**: `if __name__ == "__main__": mcp.run()`
3. **Use `sys.executable`** when spawning Python subprocesses.

### Architecture
- `core/` = Agent brain (orchestrator, intent router, prompts)
- `servers/` = MCP microservices (plugins)
- Servers load **lazily** (on-demand, not at startup)

## Adding New Functionality

### New MCP Server
1. Create `servers/{name}_server.py`
2. Add to `config.py` → `SERVERS` dict
3. Map intent in `config.py` → `INTENT_TO_SERVER`
4. Add regex patterns to `core/intent_router.py` (optional, for fast commands)

### Server Template
```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ServerName")

@mcp.tool()
def tool_name(param: str) -> str:
    """Brief description for LLM."""
    try:
        return "✓ Success"
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    mcp.run()
```

## Code Style
- **No inline comments** - Only use docstrings at function/module level
- Return strings from all tools (with ✓ for success, Error: for failures)
- Use `pathlib.Path` for file operations
- Always wrap risky operations in try/except
- Tools must have docstrings (LLM uses them)

## Testing
```powershell
python servers/file_server.py  # Should hang (waiting for input)
python main.py --status        # Check loaded servers
python main.py -c "open chrome" # Test single command
```
