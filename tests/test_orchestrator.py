# tests/test_orchestrator.py
"""Tests for the LazyOrchestrator - MCP server management."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from core.orchestrator import LazyOrchestrator


class TestLazyOrchestrator:
    """Test lazy loading orchestrator behavior."""

    @pytest.fixture
    def orchestrator(self):
        return LazyOrchestrator()

    def test_initial_state(self, orchestrator):
        assert orchestrator.sessions == {}
        assert orchestrator.loaded_servers == set()
        assert orchestrator.tool_registry == {}

    @pytest.mark.asyncio
    async def test_initialize_lazy_mode(self, orchestrator):
        with patch.object(orchestrator, "exit_stack") as mock_stack:
            mock_stack.__aenter__ = AsyncMock()
            with patch("config.STARTUP_SERVERS", []):
                await orchestrator.initialize()
                assert len(orchestrator.loaded_servers) == 0

    @pytest.mark.asyncio
    async def test_load_unknown_server_fails(self, orchestrator):
        with patch.object(orchestrator, "exit_stack"):
            result = await orchestrator.load_server("nonexistent_server")
            assert result is False

    @pytest.mark.asyncio
    async def test_load_server_already_loaded(self, orchestrator):
        orchestrator.loaded_servers.add("files")
        result = await orchestrator.load_server("files")
        assert result is True

    def test_get_tool_owner_found(self, orchestrator):
        orchestrator.tool_registry["test_tool"] = {
            "type": "function",
            "function": {"name": "test_tool"},
            "owner": "test_server",
        }
        assert orchestrator.get_tool_owner("test_tool") == "test_server"

    def test_get_tool_owner_not_found(self, orchestrator):
        assert orchestrator.get_tool_owner("nonexistent") is None

    def test_get_ollama_tools_empty(self, orchestrator):
        tools = orchestrator.get_ollama_tools()
        assert tools == []

    def test_get_ollama_tools_with_filter(self, orchestrator):
        orchestrator.tool_registry = {
            "tool1": {
                "type": "function",
                "function": {"name": "tool1"},
                "owner": "server1",
            },
            "tool2": {
                "type": "function",
                "function": {"name": "tool2"},
                "owner": "server2",
            },
        }

        tools = orchestrator.get_ollama_tools(server_filter=["server1"])
        assert len(tools) == 1
        assert tools[0]["function"]["name"] == "tool1"

    def test_available_tools_count(self, orchestrator):
        orchestrator.tool_registry = {"a": {}, "b": {}, "c": {}}
        assert orchestrator.available_tools_count == 3

    def test_loaded_server_names(self, orchestrator):
        orchestrator.loaded_servers = {"files", "apps", "system"}
        names = orchestrator.loaded_server_names
        assert set(names) == {"files", "apps", "system"}


class TestOrchestratorWithMockedMCP:
    """Test orchestrator with mocked MCP client."""

    @pytest.fixture
    def mock_session(self):
        session = AsyncMock()
        session.initialize = AsyncMock()

        mock_tool = MagicMock()
        mock_tool.name = "test_tool"
        mock_tool.description = "A test tool"
        mock_tool.inputSchema = {"type": "object", "properties": {}}

        mock_tools_response = MagicMock()
        mock_tools_response.tools = [mock_tool]
        session.list_tools = AsyncMock(return_value=mock_tools_response)

        return session

    @pytest.mark.asyncio
    async def test_call_tool_not_found(self, mock_session):
        orchestrator = LazyOrchestrator()

        with pytest.raises(ValueError, match="Tool 'unknown' not found"):
            await orchestrator.call_tool("unknown", {})

    @pytest.mark.asyncio
    async def test_call_tool_session_missing(self, mock_session):
        orchestrator = LazyOrchestrator()
        orchestrator.tool_registry["test_tool"] = {
            "type": "function",
            "function": {"name": "test_tool"},
            "owner": "test_server",
        }

        with pytest.raises(
            RuntimeError, match="Session for 'test_server' not available"
        ):
            await orchestrator.call_tool("test_tool", {})

    @pytest.mark.asyncio
    async def test_call_tool_success(self, mock_session):
        orchestrator = LazyOrchestrator()
        orchestrator.tool_registry["test_tool"] = {
            "type": "function",
            "function": {"name": "test_tool"},
            "owner": "test_server",
        }
        orchestrator.sessions["test_server"] = mock_session

        mock_result = MagicMock()
        mock_session.call_tool = AsyncMock(return_value=mock_result)

        result = await orchestrator.call_tool("test_tool", {"arg": "value"})

        mock_session.call_tool.assert_called_once_with("test_tool", {"arg": "value"})
        assert result == mock_result

    @pytest.mark.asyncio
    async def test_ensure_servers_loaded(self):
        orchestrator = LazyOrchestrator()
        orchestrator.load_server = AsyncMock(return_value=True)

        result = await orchestrator.ensure_servers_loaded(["files", "apps"])

        assert result is True
        assert orchestrator.load_server.call_count == 2

    @pytest.mark.asyncio
    async def test_ensure_servers_loaded_partial_failure(self):
        orchestrator = LazyOrchestrator()
        orchestrator.load_server = AsyncMock(side_effect=[True, False])

        result = await orchestrator.ensure_servers_loaded(["files", "unknown"])

        assert result is False
