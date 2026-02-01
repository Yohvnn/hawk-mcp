# core/intent_router.py
"""
Fast Intent Router - Pre-LLM classification for efficiency.

The goal is to avoid hitting the LLM for simple, recognizable commands.
This uses regex patterns to quickly classify user intent and determine
which MCP servers (if any) need to be loaded.
"""
import re
from typing import Tuple, List, Optional
from config import INTENT_TO_SERVER

PATTERNS = [
    (r"\b(open|read|show|display)\s+(file|document|the file)\b", "file_operation"),
    (
        r"\b(create|write|save|make)\s+(a\s+)?(new\s+)?(file|document)\b",
        "file_operation",
    ),
    (
        r"\b(create|make)\s+(a\s+)?(new\s+)?(folder|directory)\b",
        "file_operation",
    ),
    (r"\b(delete|remove|trash)\s+(file|document|the file)\b", "file_operation"),
    (r"\b(list|show|find)\s+(files?|documents?|docs?|folder)\b", "file_operation"),
    (r"\b(search|look)\s+(for|up)\s+.*(file|document|folder)\b", "file_operation"),
    (r"\bfind\s+(me\s+)?(my\s+)?\w+", "file_operation"),
    (r"\b(edit|modify|update)\s+(file|document|the file)\b", "file_operation"),
    (
        r"\b(open|launch|start|run)\s+(app|application|program)?\s*(chrome|firefox|edge|browser|notepad|vscode|code|spotify|discord|slack|terminal|explorer|word|excel|powerpoint)\b",
        "open_app",
    ),
    (r"\b(open|launch|start)\s+(the\s+)?(browser|chrome|firefox|edge)\b", "open_app"),
    (r"\bopen\s+.+\.(pdf|docx?|xlsx?|pptx?|txt|md|csv|jpg|png)\b", "open_app"),
    (r"\bopen\s+.+\s+with\s+\w+\b", "open_app"),
    (r"\bopen\s+https?://", "open_url"),
    (r"\b(go to|navigate to|visit)\s+\S+\.(com|org|net|io|dev)\b", "open_url"),
    (r"\b(set|start|create)\s+(a\s+)?(timer|alarm|countdown)\b", "timer"),
    (r"\b(remind me|reminder)\s+in\s+\d+", "timer"),
    (r"\bwait\s+\d+\s*(seconds?|minutes?|hours?)\b", "timer"),
    (
        r"\b(check|show|what('s| is)|get)\s+(my\s+)?(cpu|ram|memory|gpu|disk|system|resources?)\b",
        "system_info",
    ),
    (r"\b(system|resource)\s+(status|info|usage)\b", "system_info"),
    (r"\b(create|make|init)\s+(a\s+)?(database|db|table)\b", "database"),
    (
        r"\b(query|select|insert|update|delete)\s+(from|into)?\s*(database|db|table)?\b",
        "database",
    ),
    (r"\b(list|show|where)\s+(databases?|tables?|db)\b", "database"),
    (r"\bsql\b", "database"),
    (r"\b(weather|temperature|forecast)\b", "weather"),
    (
        r"\b(how hot|how cold|rain|sunny|cloudy)\b.*\b(today|tomorrow|outside)\b",
        "weather",
    ),
    (r"\bwhat('s| is) the weather\b", "weather"),
    (r"\b(news|headlines|top stories)\b", "news"),
    (r"\bwhat('s| is) (happening|going on)\b", "news"),
    (r"\b(what day|what date|what week|calendar)\b", "date_info"),
    (r"\bhow many days until\b", "date_info"),
]

COMPILED_PATTERNS = [(re.compile(p, re.IGNORECASE), intent) for p, intent in PATTERNS]


class IntentRouter:
    """
    Fast intent classification to determine:
    1. Which servers need to be loaded
    2. Whether we need the LLM at all (simple commands)
    """

    @staticmethod
    def classify(user_input: str) -> Tuple[str, List[str]]:
        """
        Classify user input into an intent and required servers.

        Returns:
            Tuple of (intent_name, list_of_server_names)
        """
        user_input = user_input.strip()

        for pattern, intent in COMPILED_PATTERNS:
            if pattern.search(user_input):
                servers = INTENT_TO_SERVER.get(intent, [])
                return intent, servers

        return "general", []

    @staticmethod
    def extract_quick_command(user_input: str) -> Optional[dict]:
        """
        For very simple commands, extract parameters directly without LLM.
        Returns None if LLM is needed for interpretation.

        This is an optimization for commands like:
        - "open chrome" -> {"action": "open_app", "target": "chrome"}
        - "timer 5 minutes" -> {"action": "timer", "duration": 300}
        """
        lower = user_input.lower().strip()

        # Quick app open: "open <app>"
        match = re.match(
            r"^open\s+(chrome|firefox|edge|notepad|vscode|code|spotify|discord|slack|explorer|terminal)$",
            lower,
        )
        if match:
            return {
                "action": "open_app",
                "app_name": match.group(1),
                "bypass_llm": True,
            }

        # Quick URL: "open https://..."
        match = re.match(r"^open\s+(https?://\S+)$", lower)
        if match:
            return {"action": "open_url", "url": match.group(1), "bypass_llm": True}

        # Quick timer: "timer 5 minutes"
        match = re.match(
            r"^timer\s+(\d+)\s*(s|sec|seconds?|m|min|minutes?|h|hours?)$", lower
        )
        if match:
            value = int(match.group(1))
            unit = match.group(2)[0].lower()
            multiplier = {"s": 1, "m": 60, "h": 3600}.get(unit, 60)
            return {
                "action": "timer",
                "seconds": value * multiplier,
                "bypass_llm": True,
            }

        return None
