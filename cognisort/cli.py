#!/usr/bin/env python3
"""
CogniSort CLI - GitNexus-style command line interface.

Usage:
    cognisort --help
    cognisort run
    cognisort run --debug
    cognisort setup
    cognisort setup --all
    cognisort setup --opencode --codex
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from cognisort import __version__
from cognisort.logger_config import setup_logging


def detect_assistants():
    """Detect which AI assistants are available."""
    assistants = {}

    # OpenCode
    opencode_config = Path.home() / '.config' / 'opencode' / 'opencode.json'
    assistants['opencode'] = opencode_config.exists()

    # Codex
    codex_config = Path.home() / '.codex' / 'config.toml'
    assistants['codex'] = codex_config.exists()

    # Claude Desktop
    claude_paths = [
        Path.home() / 'Library' / 'Application Support' / 'Claude' / 'claude_desktop_config.json',
        Path.home() / '.config' / 'Claude' / 'claude_desktop_config.json',
    ]
    assistants['claude_desktop'] = any(p.exists() for p in claude_paths)

    return assistants


def check_configured(assistant: str) -> bool:
    """Check if CogniSort is configured for an assistant."""
    if assistant == 'opencode':
        config_path = Path.home() / '.config' / 'opencode' / 'opencode.json'
        if config_path.exists():
            with open(config_path, 'r') as f:
                data = json.load(f)
                return 'cognisort' in data.get('mcp', {})
    elif assistant == 'codex':
        config_path = Path.home() / '.codex' / 'config.toml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                content = f.read()
                return 'cognisort' in content
    elif assistant == 'claude_desktop':
        for p in [Path.home() / 'Library' / 'Application Support' / 'Claude' / 'claude_desktop_config.json',
                  Path.home() / '.config' / 'Claude' / 'claude_desktop_config.json']:
            if p.exists():
                with open(p, 'r') as f:
                    data = json.load(f)
                    return 'cognisort' in data.get('mcpServers', {})
    return False


def show_status():
    """Show MCP configuration status."""
    print("\n" + "=" * 50)
    print("CogniSort MCP Configuration Status")
    print("=" * 50)
    print(f"Server: {get_package_path() / 'main.py'}")
    print()

    assistants = detect_assistants()
    for name, found in assistants.items():
        if found:
            configured = check_configured(name)
            status = "✅ Configured" if configured else "⚠️  Not configured"
            print(f"  {name.replace('_', ' ').title():20} {status}")
        else:
            print(f"  {name.replace('_', ' ').title():20} ❌ Not found")

    print()


def get_package_path():
    """Get the path to the cognisort package."""
    return Path(__file__).parent.resolve()


def setup_opencode():
    """Configure OpenCode MCP integration."""
    config_path = Path.home() / '.config' / 'opencode' / 'opencode.json'

    if not config_path.exists():
        print("Creating new OpenCode config...")
        data = {"mcp": {}}
    else:
        with open(config_path, 'r') as f:
            data = json.load(f)
        if 'mcp' not in data:
            data['mcp'] = {}

    # Add/update cognisort MCP
    server_path = get_package_path() / 'main.py'
    data['mcp']['cognisort'] = {
        "command": ["python3", str(server_path)],
        "type": "local"
    }

    with open(config_path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"✅ Added cognisort to OpenCode: {config_path}")


def setup_codex():
    """Configure Codex MCP integration."""
    config_path = Path.home() / '.codex' / 'config.toml'

    server_path = get_package_path() / 'main.py'

    if config_path.exists():
        with open(config_path, 'r') as f:
            content = f.read()

        # Check if already configured
        if 'cognisort' in content:
            print("✅ CogniSort already configured in Codex")
            return

        # Append to config
        with open(config_path, 'a') as f:
            f.write(f'''

[mcp_servers.cognisort]
args = ["{server_path}"]
command = "python3"
''')
        print(f"✅ Added cognisort to Codex: {config_path}")
    else:
        print(f"⚠️  Codex config not found at {config_path}")


def setup_claude_desktop():
    """Configure Claude Desktop MCP integration."""
    config_paths = [
        Path.home() / 'Library' / 'Application Support' / 'Claude' / 'claude_desktop_config.json',
        Path.home() / '.config' / 'Claude' / 'claude_desktop_config.json',
    ]

    config_path = None
    for p in config_paths:
        if p.exists():
            config_path = p
            break

    if config_path is None:
        # Create at default location
        config_path = config_paths[0]
        config_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"mcpServers": {}}
    else:
        with open(config_path, 'r') as f:
            data = json.load(f)
        if 'mcpServers' not in data:
            data['mcpServers'] = {}

    # Add cognisort MCP
    server_path = get_package_path() / 'main.py'
    data['mcpServers']['cognisort'] = {
        "command": "python3",
        "args": [str(server_path)],
        "env": {}
    }

    with open(config_path, 'w') as f:
        json.dump(data, f, indent=2)

    print(f"✅ Added cognisort to Claude Desktop: {config_path}")


def run_setup(args):
    """Run the setup process."""
    print("\n" + "=" * 50)
    print("CogniSort Setup - Configure MCP Integration")
    print("=" * 50 + "\n")

    # Detect available assistants
    assistants = detect_assistants()

    if args.all:
        # Configure all available
        if assistants.get('opencode'):
            setup_opencode()
        if assistants.get('codex'):
            setup_codex()
        if assistants.get('claude_desktop'):
            setup_claude_desktop()
    elif args.opencode or args.codex or args.claude:
        # Configure specified
        if args.opencode:
            setup_opencode()
        if args.codex:
            setup_codex()
        if args.claude:
            setup_claude_desktop()
    else:
        # Interactive mode
        print("Detected AI assistants:")
        print()

        available = []
        for name, found in assistants.items():
            status = "✅ Found" if found else "❌ Not found"
            print(f"  [{len(available) + 1}] {name.replace('_', ' ').title():20} {status}")
            if found:
                available.append(name)

        if not available:
            print("No AI assistants detected.")
            print("You can still run 'cognisort run' to start the MCP server.")
            return

        print()
        print("Select assistants to configure:")
        print("  [a] Configure all available")
        print("  [s] Skip (don't configure)")
        print()

        choice = input("Enter choice (a/s): ").strip().lower()

        if choice == 'a':
            for name in available:
                if name == 'opencode':
                    setup_opencode()
                elif name == 'codex':
                    setup_codex()
                elif name == 'claude_desktop':
                    setup_claude_desktop()

    print("\n✅ Setup complete!")
    print("Restart your AI assistant to load the new MCP server.")
    print("Then use 'cognisort run' to start the server.")


def start_server(debug=False):
    """Start the MCP server."""
    # Setup logging
    level = "DEBUG" if debug else "INFO"
    setup_logging(level=level)

    import logging
    logger = logging.getLogger(__name__)

    logger.info(f"CogniSort v{__version__} starting in MCP mode...")

    # Import and run the MCP server
    from cognisort.mcp_handlers.server import MCPServerWrapper

    server = MCPServerWrapper()

    try:
        asyncio.run(server.run())
    except KeyboardInterrupt:
        logger.info("Server stopped.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog='cognisort',
        description='CogniSort - AI-Powered File Organizer MCP Server'
    )
    parser.add_argument(
        '-V', '--version',
        action='version',
        version=f'CogniSort {__version__}'
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # run command
    run_parser = subparsers.add_parser('run', help='Start MCP server (stdio mode)')
    run_parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )

    # setup command
    setup_parser = subparsers.add_parser('setup', help='Configure MCP integration with AI assistants')
    setup_parser.add_argument(
        '--opencode',
        action='store_true',
        help='Configure OpenCode'
    )
    setup_parser.add_argument(
        '--codex',
        action='store_true',
        help='Configure Codex'
    )
    setup_parser.add_argument(
        '--claude',
        action='store_true',
        help='Configure Claude Desktop'
    )
    setup_parser.add_argument(
        '--all',
        action='store_true',
        help='Configure all available assistants'
    )
    setup_parser.add_argument(
        '--status',
        action='store_true',
        help='Show current configuration status'
    )

    args = parser.parse_args()

    if args.command == 'run':
        start_server(debug=args.debug)
    elif args.command == 'setup':
        if args.status:
            show_status()
        else:
            run_setup(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()