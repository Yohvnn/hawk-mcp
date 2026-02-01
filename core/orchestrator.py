# core/orchestrator.py
"""
Lazy-Loading MCP Orchestrator

Key Design Decisions:
1. Servers are NOT loaded at startup (unless in STARTUP_SERVERS)
2. Servers are loaded on-demand when their tools are needed
3. Once loaded, servers stay alive for the session (connection pooling)
4. Tool registry is built incrementally as servers come online
"""
import asyncio
import os
from contextlib import AsyncExitStack
from typing import Dict, List, Optional, Set
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from config import SERVERS, PYTHON_PATH, STARTUP_SERVERS


class LazyOrchestrator:
    """
    Manages MCP server connections with lazy loading.
    """

    def __init__(self):
        self.exit_stack = AsyncExitStack()
        self.sessions: Dict[str, ClientSession] = {}
        self.loaded_servers: Set[str] = set()
        self.tool_registry: Dict[str, dict] = {}
        self._lock = asyncio.Lock()

    async def initialize(self):
        """
        Called at startup. Only loads servers in STARTUP_SERVERS.
        """
        await self.exit_stack.__aenter__()

        if STARTUP_SERVERS:
            print(f"⚡ Pre-loading {len(STARTUP_SERVERS)} servers...")
            for name in STARTUP_SERVERS:
                await self.load_server(name)
        else:
            print("⚡ Lazy mode: Servers will load on-demand.")

    async def load_server(self, name: str) -> bool:
        """
        Load a single MCP server by name. Thread-safe.
        Returns True if loaded successfully, False otherwise.
        """
        async with self._lock:
            if name in self.loaded_servers:
                return True

            if name not in SERVERS:
                print(f"❌ Unknown server: {name}")
                return False

            script_path = str(SERVERS[name])

            try:
                print(f"🔌 Loading [{name}] server...")
                env = os.environ.copy()
                params = StdioServerParameters(
                    command=PYTHON_PATH, args=[script_path], env=env
                )

                read, write = await self.exit_stack.enter_async_context(
                    stdio_client(params)
                )
                session = await self.exit_stack.enter_async_context(
                    ClientSession(read, write)
                )
                await session.initialize()

                tools = await session.list_tools()
                for t in tools.tools:
                    self.tool_registry[t.name] = {
                        "type": "function",
                        "function": {
                            "name": t.name,
                            "description": t.description,
                            "parameters": t.inputSchema,
                        },
                        "owner": name,
                    }
                    print(f"   ✓ {t.name}")

                self.sessions[name] = session
                self.loaded_servers.add(name)
                return True

            except (OSError, ConnectionError, TimeoutError) as e:
                print(f"❌ Failed to load [{name}]: {e}")
                return False

    async def ensure_servers_loaded(self, server_names: List[str]) -> bool:
        """
        Ensure a list of servers are loaded. Returns True if all succeeded.
        """
        results = await asyncio.gather(
            *[self.load_server(name) for name in server_names], return_exceptions=True
        )
        return all(r is True for r in results)

    async def call_tool(self, tool_name: str, arguments: dict):
        """
        Call a tool by name. The owning server must already be loaded.
        """
        tool_info = self.tool_registry.get(tool_name)
        if not tool_info:
            raise ValueError(
                f"Tool '{tool_name}' not found. Load the appropriate server first."
            )

        owner = tool_info["owner"]
        session = self.sessions.get(owner)
        if not session:
            raise RuntimeError(f"Session for '{owner}' not available.")

        return await session.call_tool(tool_name, arguments)

    def get_ollama_tools(self, server_filter: Optional[List[str]] = None) -> List[dict]:
        """
        Get tools in Ollama format.
        If server_filter is provided, only return tools from those servers.
        """
        tools = []
        for _tool_name, info in self.tool_registry.items():
            if server_filter is None or info["owner"] in server_filter:
                tools.append({"type": info["type"], "function": info["function"]})
        return tools

    def get_tool_owner(self, tool_name: str) -> Optional[str]:
        """Get the server that owns a tool."""
        info = self.tool_registry.get(tool_name)
        return info["owner"] if info else None

    @property
    def available_tools_count(self) -> int:
        """
        Docstring for available_tools_count

        :param self: Description
        :return: Description
        :rtype: int
        """
        return len(self.tool_registry)

    @property
    def loaded_server_names(self) -> List[str]:
        """
        Docstring for loaded_server_names

        :param self: Description
        :return: Description
        :rtype: List[str]
        """
        return list(self.loaded_servers)

    async def shutdown(self):
        """Clean shutdown of all connections."""
        try:
            await self.exit_stack.aclose()
        except RuntimeError:
            pass
        print("🔌 All servers disconnected.")
