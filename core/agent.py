# core/agent.py
"""
Main Agent Loop - The Terminal Interface

This is the heart of the system. It:
1. Takes user input from the terminal
2. Uses IntentRouter for fast classification
3. Loads required MCP servers on-demand
4. Orchestrates LLM calls and tool execution
5. Returns results to the user
"""
import asyncio
from typing import List, Dict, Any, Optional

import ollama

from core.orchestrator import LazyOrchestrator
from core.intent_router import IntentRouter
from core.prompts import get_system_prompt
from config import MODEL_NAME, MAX_HISTORY_TURNS


def _get_result_text(result) -> str:
    """Safely extract text from tool result."""
    if result.content and hasattr(result.content[0], "text"):
        return result.content[0].text
    return str(result)


class TerminalAgent:
    """
    The main agent that runs in the terminal.
    """

    def __init__(self):
        self.orchestrator = LazyOrchestrator()
        self.router = IntentRouter()
        self.history: List[Dict[str, Any]] = []
        self.system_prompt = get_system_prompt()

    async def start(self):
        """Initialize the agent."""
        await self.orchestrator.initialize()
        print("\n🦅 HAWK Online. Type 'quit' to exit.\n")

    async def shutdown(self):
        """Clean shutdown."""
        await self.orchestrator.shutdown()

    def _trim_history(self):
        """Keep history within limits to manage context window."""
        if len(self.history) > MAX_HISTORY_TURNS * 2:
            self.history = self.history[-(MAX_HISTORY_TURNS * 2) :]

    async def _handle_quick_command(self, command: dict) -> Optional[str]:
        """
        Handle commands that bypass the LLM entirely.
        Returns the result string, or None if LLM is needed.
        """
        action = command.get("action")

        if action == "open_app":
            await self.orchestrator.ensure_servers_loaded(["apps"])
            app_name = command.get("app_name", "app")
            try:
                result = await self.orchestrator.call_tool(
                    "open_app", {"app_name": app_name}
                )
                return f"✓ {_get_result_text(result)}"
            except (ValueError, RuntimeError) as e:
                return f"❌ Failed to open {app_name}: {e}"

        elif action == "open_url":
            await self.orchestrator.ensure_servers_loaded(["apps"])
            url = command.get("url", "")
            try:
                result = await self.orchestrator.call_tool("open_url", {"url": url})
                return f"✓ {_get_result_text(result)}"
            except (ValueError, RuntimeError) as e:
                return f"❌ Failed to open URL: {e}"

        elif action == "timer":
            await self.orchestrator.ensure_servers_loaded(["system"])
            seconds = command.get("seconds", 0)
            try:
                result = await self.orchestrator.call_tool(
                    "set_timer", {"seconds": seconds}
                )
                return f"✓ {_get_result_text(result)}"
            except (ValueError, RuntimeError) as e:
                return f"❌ Failed to set timer: {e}"

        return None

    async def process(self, user_input: str) -> str:
        """
        Process a single user input and return the response.
        """
        user_input = user_input.strip()
        if not user_input:
            return ""

        quick_cmd = self.router.extract_quick_command(user_input)
        if quick_cmd and quick_cmd.get("bypass_llm"):
            result = await self._handle_quick_command(quick_cmd)
            if result:
                return result

        _intent, required_servers = self.router.classify(user_input)

        if required_servers:
            await self.orchestrator.ensure_servers_loaded(required_servers)

        self.history.append({"role": "user", "content": user_input})
        self._trim_history()

        messages = [{"role": "system", "content": self.system_prompt}] + self.history

        if required_servers:
            tools = self.orchestrator.get_ollama_tools(server_filter=required_servers)
        else:
            tools = self.orchestrator.get_ollama_tools()

        response = ollama.chat(
            model=MODEL_NAME, messages=messages, tools=tools if tools else None
        )

        msg = response.message  # type: ignore[attr-defined]  # pylint: disable=no-member
        if msg.tool_calls:
            self.history.append({"role": "assistant", "tool_calls": msg.tool_calls})

            tool_results = []

            for tool_call in msg.tool_calls:
                fn_name = tool_call.function.name
                fn_args = dict(tool_call.function.arguments)

                owner = self.orchestrator.get_tool_owner(fn_name)
                if owner and owner not in self.orchestrator.loaded_servers:
                    await self.orchestrator.load_server(owner)

                try:
                    print(f"🔧 {fn_name}...")
                    result = await self.orchestrator.call_tool(fn_name, fn_args)
                    content = _get_result_text(result)
                    tool_results.append(content)
                    self.history.append(
                        {
                            "role": "tool",
                            "content": f"[TOOL RESPONSE - REPORT THIS TO USER]\n{content}",
                            "name": fn_name,
                        }
                    )
                except (ValueError, RuntimeError, KeyError) as e:
                    error_msg = f"Error: {str(e)}"
                    tool_results.append(error_msg)
                    self.history.append(
                        {
                            "role": "tool",
                            "content": f"[TOOL ERROR - REPORT THIS TO USER]\n{error_msg}",
                            "name": fn_name,
                        }
                    )

            combined_results = "\n\n".join(tool_results)
            print(f"\n{combined_results}")

            self.history.append({"role": "assistant", "content": combined_results})
            return ""

        else:
            assistant_message = msg.content or ""
            self.history.append({"role": "assistant", "content": assistant_message})
            return assistant_message

    async def run_cli(self):
        """
        Run the interactive CLI loop.
        """
        await self.start()

        try:
            while True:
                try:
                    user_input = input("\n> ")
                except EOFError:
                    break

                if user_input.lower() in ["quit", "exit", "bye"]:
                    print("👋 Goodbye!")
                    break

                if user_input.lower() == "status":
                    print(f"📊 Loaded servers: {self.orchestrator.loaded_server_names}")
                    print(
                        f"🔧 Available tools: {self.orchestrator.available_tools_count}"
                    )
                    continue

                if user_input.lower() == "clear":
                    self.history = []
                    print("🧹 History cleared.")
                    continue

                response = await self.process(user_input)
                print(f"\n{response}")

        finally:
            await self.shutdown()


async def main():
    """Entry point for the CLI agent."""
    agent = TerminalAgent()
    await agent.run_cli()


if __name__ == "__main__":
    asyncio.run(main())
