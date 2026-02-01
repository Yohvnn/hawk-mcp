# servers/web_server.py
# ruff: noqa: BLE001
# pylint: disable=broad-exception-caught
"""
Web Server - MCP server for external API integrations.

Tools:
- get_weather: Get current weather using OpenWeatherMap
- get_news: Get top headlines using NewsAPI
- get_date_info: Get calendar/date information

Required environment variables:
- OPENWEATHER_API_KEY: Get free key at https://openweathermap.org/api
- NEWS_API_KEY: Get free key at https://newsapi.org/
"""
import os
from datetime import datetime
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode
import json
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("WebServices")


def _http_get(url: str, timeout: int = 10) -> dict:
    """Make an HTTP GET request and return JSON response."""
    try:
        req = Request(url, headers={"User-Agent": "HAWK-Agent/1.0"})
        with urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode())
    except HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.reason}") from e
    except URLError as e:
        raise ConnectionError(f"Network error: {e.reason}") from e
    except json.JSONDecodeError as e:
        raise ValueError("Invalid JSON response") from e


@mcp.tool()
def get_weather(city: str, country_code: str = "") -> str:
    """
    Get current weather for a city using OpenWeatherMap API.

    Args:
        city: City name (e.g., 'Bagneux', 'Paris', 'London')
        country_code: Optional 2-letter country code (e.g., 'FR', 'US', 'UK')

    Returns:
        Weather information or error message
    """
    api_key = os.environ.get("OPENWEATHER_API_KEY", "")
    if not api_key:
        return "Error: OPENWEATHER_API_KEY not set. See docs/API_KEYS.md for setup instructions."

    location = f"{city},{country_code}" if country_code else city

    params = urlencode({"q": location, "appid": api_key, "units": "metric"})

    url = f"https://api.openweathermap.org/data/2.5/weather?{params}"

    try:
        data = _http_get(url)

        weather = data["weather"][0]
        main = data["main"]
        wind = data.get("wind", {})

        result = f"""Weather in {data['name']}, {data.get('sys', {}).get('country', '')}:
• Condition: {weather['main']} ({weather['description']})
• Temperature: {main['temp']:.1f}°C (feels like {main['feels_like']:.1f}°C)
• Humidity: {main['humidity']}%
• Wind: {wind.get('speed', 0):.1f} m/s
• Pressure: {main['pressure']} hPa"""

        return result

    except KeyError as e:
        return f"Error: Unexpected API response format - {e}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_forecast(city: str, country_code: str = "", days: int = 3) -> str:
    """
    Get weather forecast for the next few days.

    Args:
        city: City name
        country_code: Optional 2-letter country code
        days: Number of days to forecast (1-5, default 3)

    Returns:
        Weather forecast or error message
    """
    api_key = os.environ.get("OPENWEATHER_API_KEY", "")
    if not api_key:
        return "Error: OPENWEATHER_API_KEY not set. See docs/API_KEYS.md for setup instructions."

    days = max(1, min(5, days))
    location = f"{city},{country_code}" if country_code else city

    params = urlencode(
        {"q": location, "appid": api_key, "units": "metric", "cnt": days * 8}
    )

    url = f"https://api.openweathermap.org/data/2.5/forecast?{params}"

    try:
        data = _http_get(url)

        city_name = data["city"]["name"]
        country = data["city"]["country"]

        forecasts = []
        seen_dates = set()

        for item in data["list"]:
            dt = datetime.fromtimestamp(item["dt"])
            date_str = dt.strftime("%A, %b %d")

            if date_str in seen_dates:
                continue
            seen_dates.add(date_str)

            weather = item["weather"][0]
            main = item["main"]

            forecasts.append(
                f"• {date_str}: {weather['main']} ({weather['description']}), "
                f"{main['temp_min']:.0f}°C - {main['temp_max']:.0f}°C"
            )

            if len(forecasts) >= days:
                break

        result = f"Forecast for {city_name}, {country}:\n" + "\n".join(forecasts)
        return result

    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_news(query: str = "", category: str = "general", country: str = "fr") -> str:
    """
    Get top news headlines using GNews API.

    Args:
        query: Optional search query for specific topics
        category: News category (general, business, technology, science, health, sports, entertainment, world, nation)
        country: 2-letter country code (fr, us, gb, de, etc.)

    Returns:
        News headlines or error message
    """
    api_key = os.environ.get("GNEWS_API_KEY", "")
    if not api_key:
        return (
            "Error: GNEWS_API_KEY not set. See docs/API_KEYS.md for setup instructions."
        )

    valid_categories = [
        "general",
        "business",
        "technology",
        "science",
        "health",
        "sports",
        "entertainment",
        "world",
        "nation",
    ]
    if category not in valid_categories:
        category = "general"

    params = {
        "token": api_key,
        "lang": "en" if country == "us" or country == "gb" else country,
        "country": country,
        "topic": category,
        "max": 5,
    }

    if query:
        params["q"] = query
        url = f"https://gnews.io/api/v4/search?{urlencode(params)}"
    else:
        url = f"https://gnews.io/api/v4/top-headlines?{urlencode(params)}"

    try:
        data = _http_get(url)

        if "errors" in data:
            return f"Error: {data['errors']}"

        articles = data.get("articles", [])

        if not articles:
            return "No news articles found for this query."

        headlines = []
        for i, article in enumerate(articles[:5], 1):
            title = article.get("title", "No title")
            source = article.get("source", {}).get("name", "Unknown")
            headlines.append(f"{i}. [{source}] {title}")

        return "📰 Top Headlines:\n" + "\n".join(headlines)

    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_date_info(date_str: str = "") -> str:
    """
    Get information about a specific date or today.

    Args:
        date_str: Date in YYYY-MM-DD format, or empty for today

    Returns:
        Date information including day of week, week number, days until/since
    """
    try:
        if date_str:
            target = datetime.strptime(date_str, "%Y-%m-%d")
        else:
            target = datetime.now()

        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        target_normalized = target.replace(hour=0, minute=0, second=0, microsecond=0)

        delta = (target_normalized - today).days

        if delta == 0:
            relative = "Today"
        elif delta == 1:
            relative = "Tomorrow"
        elif delta == -1:
            relative = "Yesterday"
        elif delta > 0:
            relative = f"In {delta} days"
        else:
            relative = f"{abs(delta)} days ago"

        week_num = target.isocalendar()[1]
        day_of_year = target.timetuple().tm_yday

        result = f"""{target.strftime('%A, %B %d, %Y')}
• {relative}
• Week {week_num} of the year
• Day {day_of_year} of {365 if target.year % 4 else 366}
• Quarter {(target.month - 1) // 3 + 1}"""

        return result

    except ValueError:
        return "Error: Invalid date format. Use YYYY-MM-DD (e.g., 2024-12-25)"


if __name__ == "__main__":
    mcp.run()
