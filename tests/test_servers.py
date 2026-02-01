# tests/test_servers.py
"""Tests for MCP server tools with mocked dependencies."""
import pytest
from unittest.mock import patch, MagicMock
import os
import json
from pathlib import Path


class TestAppServer:
    """Test app_server tools."""

    def test_app_registry_has_common_apps(self):
        from servers.app_server import APP_REGISTRY

        assert "chrome" in APP_REGISTRY
        assert "notepad" in APP_REGISTRY
        assert "vscode" in APP_REGISTRY or "code" in APP_REGISTRY
        assert "explorer" in APP_REGISTRY

    def test_app_exists_for_builtin_commands(self):
        from servers.app_server import _app_exists

        assert _app_exists("notepad") is True
        assert _app_exists("cmd") is True
        assert _app_exists("explorer") is True

    def test_app_exists_returns_false_for_unknown(self):
        from servers.app_server import _app_exists

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1)
            assert _app_exists("definitelynotanapp123") is False

    def test_open_app_unknown_app_returns_error(self):
        from servers.app_server import open_app

        with patch("servers.app_server._app_exists", return_value=False):
            result = open_app("unknownapp123")
            assert "Error" in result or "not found" in result.lower()

    def test_open_app_success(self):
        from servers.app_server import open_app

        with patch("servers.app_server._app_exists", return_value=True):
            with patch("subprocess.Popen") as mock_popen:
                result = open_app("notepad")
                assert "✓" in result or "Opened" in result

    def test_open_url_adds_https(self):
        from servers.app_server import open_url

        with patch("webbrowser.open") as mock_open:
            open_url("github.com")
            mock_open.assert_called_with("https://github.com")

    def test_open_url_preserves_https(self):
        from servers.app_server import open_url

        with patch("webbrowser.open") as mock_open:
            open_url("https://github.com")
            mock_open.assert_called_with("https://github.com")

    def test_list_known_apps(self):
        from servers.app_server import list_known_apps

        result = list_known_apps()
        assert "notepad" in result.lower()
        assert "chrome" in result.lower()


class TestFileServer:
    """Test file_server tools."""

    def test_list_files_current_dir(self, tmp_path):
        from servers.file_server import list_files

        (tmp_path / "test.txt").write_text("hello")
        (tmp_path / "subdir").mkdir()

        result = list_files(str(tmp_path))
        assert "test.txt" in result
        assert "subdir" in result

    def test_list_files_nonexistent_dir(self):
        from servers.file_server import list_files

        result = list_files("/nonexistent/path/12345")
        assert (
            "Error" in result
            or "not found" in result.lower()
            or "does not exist" in result.lower()
        )

    def test_read_file_success(self, tmp_path):
        from servers.file_server import read_file

        test_file = tmp_path / "test.txt"
        test_file.write_text("Hello, World!")

        result = read_file(str(test_file))
        assert "Hello, World!" in result

    def test_read_file_not_found(self):
        from servers.file_server import read_file

        result = read_file("/nonexistent/file.txt")
        assert "Error" in result or "not found" in result.lower()

    def test_write_file_creates_file(self, tmp_path):
        from servers.file_server import write_file

        test_file = tmp_path / "new_file.txt"
        result = write_file(str(test_file), "Test content")

        assert "✓" in result or "Created" in result or "Wrote" in result
        assert test_file.exists()
        assert test_file.read_text() == "Test content"

    def test_delete_file_success(self, tmp_path):
        from servers.file_server import delete_file

        test_file = tmp_path / "to_delete.txt"
        test_file.write_text("delete me")

        result = delete_file(str(test_file))
        assert "✓" in result or "Deleted" in result
        assert not test_file.exists()

    def test_delete_file_not_found(self):
        from servers.file_server import delete_file

        result = delete_file("/nonexistent/file.txt")
        assert "Error" in result or "not found" in result.lower()


class TestWebServer:
    """Test web_server tools with mocked HTTP."""

    def test_get_weather_no_api_key(self):
        from servers.web_server import get_weather

        with patch.dict(os.environ, {}, clear=True):
            result = get_weather("Paris")
            assert "OPENWEATHER_API_KEY not set" in result
            assert "docs/API_KEYS.md" in result

    def test_get_weather_success(self):
        from servers.web_server import get_weather

        mock_response = {
            "name": "Paris",
            "sys": {"country": "FR"},
            "weather": [{"main": "Clear", "description": "clear sky"}],
            "main": {
                "temp": 22.5,
                "feels_like": 23.0,
                "humidity": 60,
                "pressure": 1015,
            },
            "wind": {"speed": 3.5},
        }

        with patch.dict(os.environ, {"OPENWEATHER_API_KEY": "fake_key"}):
            with patch("servers.web_server._http_get", return_value=mock_response):
                result = get_weather("Paris")

                assert "Paris" in result
                assert "22" in result
                assert "Clear" in result or "clear" in result

    def test_get_news_no_api_key(self):
        from servers.web_server import get_news

        with patch.dict(os.environ, {}, clear=True):
            result = get_news()
            assert "NEWS_API_KEY not set" in result
            assert "docs/API_KEYS.md" in result

    def test_get_date_info_today(self):
        from servers.web_server import get_date_info

        result = get_date_info()
        assert "Today" in result
        assert "Week" in result

    def test_get_date_info_specific_date(self):
        from servers.web_server import get_date_info

        result = get_date_info("2026-12-25")
        assert "December" in result or "Dec" in result
        assert "25" in result

    def test_get_date_info_invalid_format(self):
        from servers.web_server import get_date_info

        result = get_date_info("invalid-date")
        assert "Error" in result


class TestSystemServer:
    """Test system_server tools."""

    @pytest.fixture(autouse=True)
    def mock_gputil(self):
        """Mock GPUtil to avoid distutils import error on Python 3.12+."""
        import sys

        mock_gputil = MagicMock()
        mock_gputil.getGPUs = MagicMock(return_value=[])
        sys.modules["GPUtil"] = mock_gputil
        yield

    def test_check_resources(self):
        from servers.system_server import check_resources

        result = check_resources()
        assert "CPU" in result or "cpu" in result.lower()
        assert "RAM" in result or "Memory" in result or "memory" in result.lower()

    def test_set_timer(self):
        from servers.system_server import set_timer

        with patch("servers.system_server.threading.Thread") as mock_thread:
            mock_thread_instance = MagicMock()
            mock_thread.return_value = mock_thread_instance

            result = set_timer(10, "test timer")

            assert "Timer" in result or "⏱️" in result
            mock_thread.assert_called_once()

    def test_get_system_info(self):
        from servers.system_server import get_system_info

        result = get_system_info()
        assert "OS" in result or "Windows" in result or "system" in result.lower()
