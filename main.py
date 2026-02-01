# main.py
"""
HAWK - Local AI Terminal Agent

Entry point for the boot-time terminal agent.
Designed to be lightweight and fast to start.

Usage:
    python main.py           # Interactive CLI mode
    python main.py --status  # Show system status
    python main.py --help    # Show help

To run at Windows startup:
    1. Create a shortcut to this script
    2. Place in: shell:startup (Win+R, type shell:startup)
    3. Or use Task Scheduler for more control
"""
import sys
import asyncio
import argparse


def print_banner():
    """Print the startup banner."""
    print(
        """
    ╔═══════════════════════════════════════════╗
    ║           🦅 HAWK Terminal                ║
    ║       Local AI Orchestrator v1.0          ║
    ╚═══════════════════════════════════════════╝
    """
    )


def main():
    parser = argparse.ArgumentParser(
        description="HAWK - Local AI Terminal Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py              Start interactive mode
  python main.py --status     Check system status
  python main.py -c "open chrome"  Run single command
        """,
    )
    parser.add_argument(
        "-c", "--command", type=str, help="Execute a single command and exit"
    )
    parser.add_argument(
        "--status", action="store_true", help="Show system status and exit"
    )
    parser.add_argument(
        "--no-banner", action="store_true", help="Suppress the startup banner"
    )

    args = parser.parse_args()

    from core.agent import TerminalAgent

    async def run():
        agent = TerminalAgent()

        if args.status:
            await agent.orchestrator.initialize()
            print(f"📊 Loaded servers: {agent.orchestrator.loaded_server_names}")
            print(f"🔧 Available tools: {agent.orchestrator.available_tools_count}")
            await agent.orchestrator.shutdown()
            return

        if args.command:
            await agent.start()
            response = await agent.process(args.command)
            print(response)
            await agent.shutdown()
            return

        if not args.no_banner:
            print_banner()

        await agent.run_cli()

    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\n👋 Interrupted. Goodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
