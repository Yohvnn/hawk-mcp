# tests/test_intent_router.py
"""Tests for the IntentRouter - fast pre-LLM classification."""
import pytest
from core.intent_router import IntentRouter, COMPILED_PATTERNS


class TestIntentClassification:
    """Test intent classification from user input."""

    @pytest.fixture
    def router(self):
        return IntentRouter()

    @pytest.mark.parametrize(
        "user_input,expected_intent",
        [
            ("open chrome", "open_app"),
            ("launch firefox", "open_app"),
            ("start vscode", "open_app"),
            ("open the browser", "open_app"),
        ],
    )
    def test_open_app_intent(self, router, user_input, expected_intent):
        intent, servers = router.classify(user_input)
        assert intent == expected_intent
        assert "apps" in servers

    @pytest.mark.parametrize(
        "user_input,expected_intent",
        [
            ("open https://google.com", "open_url"),
            ("go to github.com", "open_url"),
            ("visit python.org", "open_url"),
        ],
    )
    def test_open_url_intent(self, router, user_input, expected_intent):
        intent, servers = router.classify(user_input)
        assert intent == expected_intent
        assert "apps" in servers

    @pytest.mark.parametrize(
        "user_input,expected_intent",
        [
            ("create a file", "file_operation"),
            ("read file test.txt", "file_operation"),
            ("delete the file", "file_operation"),
            ("list files", "file_operation"),
            ("find documents", "file_operation"),
        ],
    )
    def test_file_operation_intent(self, router, user_input, expected_intent):
        intent, servers = router.classify(user_input)
        assert intent == expected_intent
        assert "files" in servers

    @pytest.mark.parametrize(
        "user_input,expected_intent",
        [
            ("set a timer for 5 minutes", "timer"),
            ("remind me in 10", "timer"),
            ("start a countdown", "timer"),
        ],
    )
    def test_timer_intent(self, router, user_input, expected_intent):
        intent, servers = router.classify(user_input)
        assert intent == expected_intent
        assert "system" in servers

    @pytest.mark.parametrize(
        "user_input,expected_intent",
        [
            ("check my cpu", "system_info"),
            ("show ram usage", "system_info"),
            ("what's my memory", "system_info"),
            ("system status", "system_info"),
        ],
    )
    def test_system_info_intent(self, router, user_input, expected_intent):
        intent, servers = router.classify(user_input)
        assert intent == expected_intent
        assert "system" in servers

    @pytest.mark.parametrize(
        "user_input,expected_intent",
        [
            ("what's the weather in paris", "weather"),
            ("temperature in london", "weather"),
            ("forecast for tomorrow", "weather"),
            ("how hot is it today outside", "weather"),
        ],
    )
    def test_weather_intent(self, router, user_input, expected_intent):
        intent, servers = router.classify(user_input)
        assert intent == expected_intent
        assert "web" in servers

    @pytest.mark.parametrize(
        "user_input,expected_intent",
        [
            ("show me the news", "news"),
            ("top headlines", "news"),
            ("what's happening", "news"),
        ],
    )
    def test_news_intent(self, router, user_input, expected_intent):
        intent, servers = router.classify(user_input)
        assert intent == expected_intent
        assert "web" in servers

    def test_general_intent_fallback(self, router):
        intent, servers = router.classify("hello how are you")
        assert intent == "general"
        assert servers == []

    def test_empty_input(self, router):
        intent, servers = router.classify("")
        assert intent == "general"
        assert servers == []


class TestQuickCommandExtraction:
    """Test LLM-bypass quick command extraction."""

    @pytest.fixture
    def router(self):
        return IntentRouter()

    @pytest.mark.parametrize(
        "user_input,expected_app",
        [
            ("open chrome", "chrome"),
            ("open notepad", "notepad"),
            ("open vscode", "vscode"),
            ("open spotify", "spotify"),
        ],
    )
    def test_quick_open_app(self, router, user_input, expected_app):
        result = router.extract_quick_command(user_input)
        assert result is not None
        assert result["action"] == "open_app"
        assert result["app_name"] == expected_app
        assert result["bypass_llm"] is True

    def test_quick_open_url(self, router):
        result = router.extract_quick_command("open https://github.com")
        assert result is not None
        assert result["action"] == "open_url"
        assert result["url"] == "https://github.com"
        assert result["bypass_llm"] is True

    @pytest.mark.parametrize(
        "user_input,expected_seconds",
        [
            ("timer 5 seconds", 5),
            ("timer 5 s", 5),
            ("timer 2 minutes", 120),
            ("timer 2 min", 120),
            ("timer 1 hour", 3600),
        ],
    )
    def test_quick_timer(self, router, user_input, expected_seconds):
        result = router.extract_quick_command(user_input)
        assert result is not None
        assert result["action"] == "timer"
        assert result["seconds"] == expected_seconds
        assert result["bypass_llm"] is True

    def test_no_quick_command_for_complex_input(self, router):
        result = router.extract_quick_command(
            "please open chrome and then go to google"
        )
        assert result is None

    def test_no_quick_command_for_unknown_app(self, router):
        result = router.extract_quick_command("open unknownapp123")
        assert result is None
