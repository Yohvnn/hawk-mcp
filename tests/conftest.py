# tests/conftest.py
"""Pytest configuration and shared fixtures."""
import pytest
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture(scope="session")
def project_root_path():
    """Return the project root path."""
    return project_root


@pytest.fixture
def mock_env_api_keys(monkeypatch):
    """Set up mock API keys in environment."""
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test_weather_key_123")
    monkeypatch.setenv("NEWS_API_KEY", "test_news_key_456")


@pytest.fixture
def clean_env(monkeypatch):
    """Remove API keys from environment for testing missing key scenarios."""
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    monkeypatch.delenv("NEWS_API_KEY", raising=False)
