# tests/test_agent.py
"""Tests for the TerminalAgent - main agent loop."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from core.agent import TerminalAgent


class TestTerminalAgent:
    """Test the main terminal agent."""

    @pytest.fixture
    def mock_orchestrator(self):
        orchestrator = AsyncMock()
        orchestrator.initialize = AsyncMock()
        orchestrator.shutdown = AsyncMock()
        orchestrator.ensure_servers_loaded = AsyncMock(return_value=True)
        orchestrator.load_server = AsyncMock(return_value=True)
        orchestrator.loaded_servers = set()
        orchestrator.get_ollama_tools = MagicMock(return_value=[])
        orchestrator.get_tool_owner = MagicMock(return_value=None)
        return orchestrator

    @pytest.fixture
    def mock_router(self):
        router = MagicMock()
        router.classify = MagicMock(return_value=("general", []))
        router.extract_quick_command = MagicMock(return_value=None)
        return router

    @pytest.fixture
    def agent(self, mock_orchestrator, mock_router):
        with patch("core.agent.LazyOrchestrator", return_value=mock_orchestrator):
            with patch("core.agent.IntentRouter", return_value=mock_router):
                agent = TerminalAgent()
                agent.orchestrator = mock_orchestrator
                agent.router = mock_router
                return agent

    @pytest.mark.asyncio
    async def test_start_initializes_orchestrator(self, agent, mock_orchestrator):
        with patch("builtins.print"):
            await agent.start()
        mock_orchestrator.initialize.assert_called_once()

    @pytest.mark.asyncio
    async def test_shutdown_closes_orchestrator(self, agent, mock_orchestrator):
        await agent.shutdown()
        mock_orchestrator.shutdown.assert_called_once()

    def test_trim_history_keeps_within_limit(self, agent):
        agent.history = [{"role": "user", "content": f"msg{i}"} for i in range(100)]
        agent._trim_history()
        from config import MAX_HISTORY_TURNS

        assert len(agent.history) <= MAX_HISTORY_TURNS * 2

    @pytest.mark.asyncio
    async def test_handle_quick_command_open_app(self, agent, mock_orchestrator):
        mock_result = MagicMock()
        mock_result.content = [MagicMock(text="✓ Opened notepad")]
        mock_orchestrator.call_tool = AsyncMock(return_value=mock_result)

        result = await agent._handle_quick_command(
            {"action": "open_app", "app_name": "notepad", "bypass_llm": True}
        )

        assert "notepad" in result.lower() or "✓" in result

    @pytest.mark.asyncio
    async def test_handle_quick_command_open_url(self, agent, mock_orchestrator):
        mock_result = MagicMock()
        mock_result.content = [MagicMock(text="✓ Opened https://github.com")]
        mock_orchestrator.call_tool = AsyncMock(return_value=mock_result)

        result = await agent._handle_quick_command(
            {"action": "open_url", "url": "https://github.com", "bypass_llm": True}
        )

        assert "github" in result.lower() or "✓" in result

    @pytest.mark.asyncio
    async def test_handle_quick_command_timer(self, agent, mock_orchestrator):
        mock_result = MagicMock()
        mock_result.content = [MagicMock(text="Timer set for 300s")]
        mock_orchestrator.call_tool = AsyncMock(return_value=mock_result)

        result = await agent._handle_quick_command(
            {"action": "timer", "seconds": 300, "bypass_llm": True}
        )

        assert result is not None

    @pytest.mark.asyncio
    async def test_handle_quick_command_unknown_action(self, agent):
        result = await agent._handle_quick_command({"action": "unknown_action"})
        assert result is None

    @pytest.mark.asyncio
    async def test_process_empty_input(self, agent):
        result = await agent.process("")
        assert result == ""

    @pytest.mark.asyncio
    async def test_process_with_quick_command(self, agent, mock_orchestrator):
        agent.router.extract_quick_command = MagicMock(
            return_value={
                "action": "open_app",
                "app_name": "notepad",
                "bypass_llm": True,
            }
        )

        mock_result = MagicMock()
        mock_result.content = [MagicMock(text="✓ Opened notepad")]
        mock_orchestrator.call_tool = AsyncMock(return_value=mock_result)

        result = await agent.process("open notepad")

        assert "notepad" in result.lower() or "✓" in result


class TestAgentWithMockedOllama:
    """Test agent with mocked Ollama responses."""

    @pytest.fixture
    def mock_orchestrator(self):
        orchestrator = AsyncMock()
        orchestrator.initialize = AsyncMock()
        orchestrator.shutdown = AsyncMock()
        orchestrator.ensure_servers_loaded = AsyncMock(return_value=True)
        orchestrator.load_server = AsyncMock(return_value=True)
        orchestrator.loaded_servers = set()
        orchestrator.get_ollama_tools = MagicMock(return_value=[])
        orchestrator.get_tool_owner = MagicMock(return_value=None)
        return orchestrator

    @pytest.fixture
    def agent(self, mock_orchestrator):
        with patch("core.agent.LazyOrchestrator", return_value=mock_orchestrator):
            agent = TerminalAgent()
            agent.orchestrator = mock_orchestrator
            return agent

    @pytest.mark.asyncio
    async def test_process_general_query_no_tools(self, agent):
        mock_response = MagicMock()
        mock_response.message.tool_calls = None
        mock_response.message.content = "Hello! How can I help you?"

        with patch("ollama.chat", return_value=mock_response):
            result = await agent.process("hello")

        assert result == "Hello! How can I help you?"
        assert len(agent.history) == 2

    @pytest.mark.asyncio
    async def test_process_with_tool_calls(self, agent, mock_orchestrator):
        mock_tool_call = MagicMock()
        mock_tool_call.function.name = "get_weather"
        mock_tool_call.function.arguments = {"city": "Paris"}

        mock_response1 = MagicMock()
        mock_response1.message.tool_calls = [mock_tool_call]
        mock_response1.message.content = ""
        mock_response1.message.role = "assistant"

        mock_response2 = MagicMock()
        mock_response2.message.content = "The weather in Paris is sunny, 22°C"
        mock_response2.message.tool_calls = None

        mock_tool_result = MagicMock()
        mock_tool_result.content = [MagicMock(text="Weather in Paris: Sunny, 22°C")]

        mock_orchestrator.call_tool = AsyncMock(return_value=mock_tool_result)
        mock_orchestrator.get_tool_owner = MagicMock(return_value="web")
        mock_orchestrator.loaded_servers = {"web"}

        with patch("ollama.chat", side_effect=[mock_response1, mock_response2]):
            with patch("builtins.print") as mock_print:
                result = await agent.process("what's the weather in paris")

        assert result == ""
        printed_output = " ".join(str(call) for call in mock_print.call_args_list)
        assert "Paris" in printed_output or "Weather" in printed_output

    @pytest.mark.asyncio
    async def test_history_includes_tool_response(self, agent, mock_orchestrator):
        mock_tool_call = MagicMock()
        mock_tool_call.function.name = "check_resources"
        mock_tool_call.function.arguments = {}

        mock_response1 = MagicMock()
        mock_response1.message.tool_calls = [mock_tool_call]
        mock_response1.message.content = ""
        mock_response1.message.role = "assistant"

        mock_response2 = MagicMock()
        mock_response2.message.content = "CPU: 45%, RAM: 68%"
        mock_response2.message.tool_calls = None

        mock_tool_result = MagicMock()
        mock_tool_result.content = [MagicMock(text="CPU: 45%, RAM: 68%")]

        mock_orchestrator.call_tool = AsyncMock(return_value=mock_tool_result)
        mock_orchestrator.get_tool_owner = MagicMock(return_value="system")
        mock_orchestrator.loaded_servers = {"system"}

        with patch("ollama.chat", side_effect=[mock_response1, mock_response2]):
            with patch("builtins.print"):
                await agent.process("check system")

        tool_messages = [m for m in agent.history if m.get("role") == "tool"]
        assert len(tool_messages) >= 1
        assert "[TOOL RESPONSE" in tool_messages[0]["content"]
