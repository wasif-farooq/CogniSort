#!/usr/bin/env python3
"""
MCP Server Setup Script

Automatically integrates ai-file-organizer MCP with:
- OpenCode
- Codex
- Claude Desktop

Usage:
    python3 setup.py                 # Interactive mode
    python3 setup.py --all          # Configure all detected
    python3 setup.py --status       # Show current status
    python3 setup.py --remove       # Remove from all
    python3 setup.py --opencode     # Configure specific
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_status(msg, status='info'):
    symbols = {'ok': '✓', 'error': '✗', 'warn': '⚠', 'info': '•', 'skip': '○'}
    color = {'ok': Colors.GREEN, 'error': Colors.RED, 'warn': Colors.YELLOW, 'info': Colors.BLUE, 'skip': Colors.YELLOW}
    print(f"{color.get(status, '')}{symbols.get(status, '•')}{Colors.END} {msg}")


class MCPSetup:
    MCP_SERVER_NAME = "cognisort"
    SERVER_PATH = Path(__file__).parent / "cognisort" / "main.py"

    def __init__(self, dry_run=False, verbose=False):
        self.dry_run = dry_run
        self.verbose = verbose

    def detect_assistants(self) -> dict:
        """Detect which AI assistants are available."""
        assistants = {
            'opencode': self._detect_opencode(),
            'codex': self._detect_codex(),
            'claude_desktop': self._detect_claude_desktop()
        }
        return assistants

    def _detect_opencode(self) -> dict:
        """Detect OpenCode config."""
        config_path = Path.home() / '.config' / 'opencode' / 'opencode.json'
        return {
            'found': config_path.exists(),
            'path': str(config_path),
            'type': 'json',
            'key': 'mcp'
        }

    def _detect_codex(self) -> dict:
        """Detect Codex config."""
        config_path = Path.home() / '.codex' / 'config.toml'
        return {
            'found': config_path.exists(),
            'path': str(config_path),
            'type': 'toml',
            'key': 'mcp_servers'
        }

    def _detect_claude_desktop(self) -> dict:
        """Detect Claude Desktop config."""
        possible_paths = [
            Path.home() / 'Library' / 'Application Support' / 'Claude' / 'claude_desktop_config.json',
            Path.home() / '.config' / 'Claude' / 'claude_desktop_config.json',
            Path(os.getenv('APPDATA', '')) / 'Claude' / 'claude_desktop_config.json'
        ]

        for path in possible_paths:
            if path.exists():
                return {
                    'found': True,
                    'path': str(path),
                    'type': 'json',
                    'key': 'mcpServers'
                }

        # Return default path even if not exists (for creation)
        return {
            'found': False,
            'path': str(possible_paths[0]),
            'type': 'json',
            'key': 'mcpServers'
        }

    def check_mcp_configured(self, assistant: str) -> bool:
        """Check if MCP is already configured for an assistant."""
        config = self.detect_assistants()[assistant]

        if not config['found']:
            return False

        if config['type'] == 'json':
            with open(config['path'], 'r') as f:
                data = json.load(f)
            return self.MCP_SERVER_NAME in data.get(config['key'], {})

        elif config['type'] == 'toml':
            try:
                import tomli
            except ImportError:
                # Fallback: read as text and check
                with open(config['path'], 'r') as f:
                    content = f.read()
                return f'mcp_servers.{self.MCP_SERVER_NAME}' in content

            with open(config['path'], 'rb') as f:
                data = tomli.load(f)
            return 'mcp_servers' in data and self.MCP_SERVER_NAME in data['mcp_servers']

        return False

    def add_to_opencode(self, dry_run=False) -> bool:
        """Add MCP to OpenCode config."""
        config = self._detect_opencode()

        if not config['found']:
            print_status(f"OpenCode config not found at {config['path']}", 'warn')
            return False

        try:
            with open(config['path'], 'r') as f:
                data = json.load(f)

            if 'mcp' not in data:
                data['mcp'] = {}

            if self.MCP_SERVER_NAME in data['mcp']:
                print_status(f"Already configured in OpenCode", 'skip')
                return True

            data['mcp'][self.MCP_SERVER_NAME] = {
                "command": ["python3", str(self.SERVER_PATH)],
                "type": "local"
            }

            if dry_run:
                print_status(f"Would add to OpenCode: {json.dumps(data['mcp'][self.MCP_SERVER_NAME], indent=2)}", 'info')
                return True

            with open(config['path'], 'w') as f:
                json.dump(data, f, indent=2)

            print_status(f"Added to OpenCode config", 'ok')
            return True

        except Exception as e:
            print_status(f"Failed to update OpenCode: {e}", 'error')
            return False

    def add_to_codex(self, dry_run=False) -> bool:
        """Add MCP to Codex config."""
        config = self._detect_codex()

        if not config['found']:
            print_status(f"Codex config not found at {config['path']}", 'warn')
            return False

        # Check if already configured by reading the file
        try:
            with open(config['path'], 'r') as f:
                content = f.read()

            if f'mcp_servers.{self.MCP_SERVER_NAME}' in content or f'[{self.MCP_SERVER_NAME}]' in content:
                print_status(f"Already configured in Codex", 'skip')
                return True

        except Exception as e:
            print_status(f"Could not read Codex config: {e}", 'warn')

        # Use text append method
        return self._add_to_codex_text(config['path'], dry_run)

    def _add_to_codex_text(self, path: str, dry_run: bool) -> bool:
        """Add MCP to Codex config by text append (fallback)."""
        new_entry = f'''

[mcp_servers.{self.MCP_SERVER_NAME}]
args = ["{self.SERVER_PATH}"]
command = "python3"
'''
        if dry_run:
            print_status(f"Would append to Codex: {new_entry}", 'info')
            return True

        with open(path, 'a') as f:
            f.write(new_entry)

        print_status(f"Added to Codex config (text append)", 'ok')
        return True

    def add_to_claude_desktop(self, dry_run=False) -> bool:
        """Add MCP to Claude Desktop config."""
        config = self._detect_claude_desktop()

        # If config doesn't exist, create it with proper structure
        if not config['found']:
            print_status(f"Claude Desktop config not found, will create at {config['path']}", 'warn')
            parent = Path(config['path']).parent
            if not parent.exists():
                parent.mkdir(parents=True)

        try:
            if Path(config['path']).exists():
                with open(config['path'], 'r') as f:
                    data = json.load(f)
            else:
                data = {"mcpServers": {}}

            if self.MCP_SERVER_NAME in data.get('mcpServers', {}):
                print_status(f"Already configured in Claude Desktop", 'skip')
                return True

            data['mcpServers'][self.MCP_SERVER_NAME] = {
                "command": "python3",
                "args": [str(self.SERVER_PATH)],
                "env": {}
            }

            if dry_run:
                print_status(f"Would add to Claude Desktop: {json.dumps(data['mcpServers'][self.MCP_SERVER_NAME], indent=2)}", 'info')
                return True

            with open(config['path'], 'w') as f:
                json.dump(data, f, indent=2)

            print_status(f"Added to Claude Desktop config", 'ok')
            return True

        except Exception as e:
            print_status(f"Failed to update Claude Desktop: {e}", 'error')
            return False

    def remove_from_opencode(self, dry_run=False) -> bool:
        """Remove MCP from OpenCode config."""
        config = self._detect_opencode()

        if not config['found']:
            return False

        try:
            with open(config['path'], 'r') as f:
                data = json.load(f)

            if self.MCP_SERVER_NAME not in data.get('mcp', {}):
                print_status("Not configured in OpenCode", 'skip')
                return True

            del data['mcp'][self.MCP_SERVER_NAME]

            if dry_run:
                print_status(f"Would remove from OpenCode", 'info')
                return True

            with open(config['path'], 'w') as f:
                json.dump(data, f, indent=2)

            print_status(f"Removed from OpenCode config", 'ok')
            return True

        except Exception as e:
            print_status(f"Failed to remove from OpenCode: {e}", 'error')
            return False

    def remove_from_codex(self, dry_run=False) -> bool:
        """Remove MCP from Codex config."""
        config = self._detect_codex()

        if not config['found']:
            return False

        try:
            # Read file and remove the MCP section by text manipulation
            with open(config['path'], 'r') as f:
                lines = f.readlines()

            # Check if we need to remove anything
            needs_removal = False
            start_idx = -1

            for i, line in enumerate(lines):
                if f'mcp_servers.{self.MCP_SERVER_NAME}' in line:
                    needs_removal = True
                    start_idx = i
                    break

            if not needs_removal:
                print_status("Not configured in Codex", 'skip')
                return True

            # Find the end of this section (next [mcp_servers.*] or end of file)
            end_idx = len(lines)
            for i in range(start_idx + 1, len(lines)):
                if lines[i].strip().startswith('[') and 'mcp_servers' in lines[i]:
                    end_idx = i
                    break

            if dry_run:
                print_status(f"Would remove MCP entry from Codex", 'info')
                return True

            # Remove the lines
            new_lines = lines[:start_idx] + lines[end_idx:]

            with open(config['path'], 'w') as f:
                f.writelines(new_lines)

            print_status(f"Removed from Codex config", 'ok')
            return True

        except Exception as e:
            print_status(f"Failed to remove from Codex: {e}", 'error')
            return False

    def remove_from_claude_desktop(self, dry_run=False) -> bool:
        """Remove MCP from Claude Desktop config."""
        config = self._detect_claude_desktop()

        if not Path(config['path']).exists():
            return False

        try:
            with open(config['path'], 'r') as f:
                data = json.load(f)

            if self.MCP_SERVER_NAME not in data.get('mcpServers', {}):
                print_status("Not configured in Claude Desktop", 'skip')
                return True

            del data['mcpServers'][self.MCP_SERVER_NAME]

            if dry_run:
                print_status(f"Would remove from Claude Desktop", 'info')
                return True

            with open(config['path'], 'w') as f:
                json.dump(data, f, indent=2)

            print_status(f"Removed from Claude Desktop config", 'ok')
            return True

        except Exception as e:
            print_status(f"Failed to remove from Claude Desktop: {e}", 'error')
            return False

    def show_status(self):
        """Show current configuration status."""
        print(f"\n{Colors.BOLD}MCP Server Configuration Status{Colors.END}")
        print(f"Server: {self.SERVER_PATH}")
        print()

        assistants = self.detect_assistants()

        for name, config in assistants.items():
            if config['found']:
                configured = self.check_mcp_configured(name)
                status = f"{Colors.GREEN}Configured{Colors.END}" if configured else f"{Colors.YELLOW}Not configured{Colors.END}"
                print(f"  {name.replace('_', ' ').title()}: {status}")
                print(f"    Config: {config['path']}")
            else:
                print(f"  {name.replace('_', ' ').title()}: {Colors.RED}Not found{Colors.END}")
                print(f"    Expected: {config['path']}")
            print()

    def interactive_menu(self):
        """Show interactive menu for setup."""
        print(f"\n{Colors.BOLD}╔════════════════════════════════════════╗")
        print(f"║  AI File Organizer MCP Setup           ║")
        print(f"╚════════════════════════════════════════╝{Colors.END}")
        print()

        assistants = self.detect_assistants()

        available = []
        print(f"{Colors.BOLD}Available assistants:{Colors.END}")
        for name, config in assistants.items():
            name_display = name.replace('_', ' ').title()
            if config['found']:
                configured = " (configured)" if self.check_mcp_configured(name) else ""
                print(f"  [{len(available)+1}] {name_display}{configured}")
                available.append(name)
            else:
                print(f"  [ ] {name_display} - not found")

        print()
        print(f"  [a] Configure all available")
        print(f"  [s] Show status")
        print(f"  [r] Remove from all")
        print(f"  [q] Quit")
        print()

        choice = input(f"{Colors.BOLD}Select option:{Colors.END} ").strip().lower()

        if choice == 'q':
            print("Exiting.")
            sys.exit(0)
        elif choice == 's':
            self.show_status()
            return
        elif choice == 'r':
            self._remove_from_all()
            return
        elif choice == 'a':
            for name in available:
                if name == 'opencode':
                    self.add_to_opencode(self.dry_run)
                elif name == 'codex':
                    self.add_to_codex(self.dry_run)
                elif name == 'claude_desktop':
                    self.add_to_claude_desktop(self.dry_run)
            return
        else:
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(available):
                    name = available[idx]
                    if name == 'opencode':
                        self.add_to_opencode(self.dry_run)
                    elif name == 'codex':
                        self.add_to_codex(self.dry_run)
                    elif name == 'claude_desktop':
                        self.add_to_claude_desktop(self.dry_run)
                else:
                    print("Invalid selection.")
            except ValueError:
                print("Invalid option.")

    def _remove_from_all(self):
        """Remove MCP from all configured assistants."""
        print_status("Removing from all assistants...", 'info')
        self.remove_from_opencode(self.dry_run)
        self.remove_from_codex(self.dry_run)
        self.remove_from_claude_desktop(self.dry_run)


def main():
    parser = argparse.ArgumentParser(
        description='Setup AI File Organizer MCP server with Claude, Codex, and OpenCode',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python3 setup.py                 # Interactive mode
  python3 setup.py --all           # Configure all detected
  python3 setup.py --status        # Show current status
  python3 setup.py --opencode      # Configure OpenCode only
  python3 setup.py --remove       # Remove from all
  python3 setup.py --all --dry-run # Preview without applying
        '''
    )

    parser.add_argument('--all', action='store_true', help='Configure all detected assistants')
    parser.add_argument('--opencode', action='store_true', help='Configure OpenCode')
    parser.add_argument('--codex', action='store_true', help='Configure Codex')
    parser.add_argument('--claude', action='store_true', help='Configure Claude Desktop')
    parser.add_argument('--remove', action='store_true', help='Remove MCP from all assistants')
    parser.add_argument('--status', action='store_true', help='Show configuration status')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without applying')

    args = parser.parse_args()

    setup = MCPSetup(dry_run=args.dry_run, verbose=False)

    # If no arguments, run interactive mode
    if not any([args.all, args.opencode, args.codex, args.claude, args.remove, args.status]):
        setup.interactive_menu()
        return

    # Handle status
    if args.status:
        setup.show_status()
        return

    # Handle remove
    if args.remove:
        setup._remove_from_all()
        return

    # Handle specific and all options
    if args.all:
        print(f"\n{Colors.BOLD}Configuring all detected assistants...{Colors.END}\n")
        assistants = setup.detect_assistants()
        for name, config in assistants.items():
            if config['found']:
                if name == 'opencode':
                    setup.add_to_opencode(args.dry_run)
                elif name == 'codex':
                    setup.add_to_codex(args.dry_run)
                elif name == 'claude_desktop':
                    setup.add_to_claude_desktop(args.dry_run)
            else:
                print_status(f"{name.replace('_', ' ').title()} not found, skipping", 'skip')
    elif args.opencode:
        setup.add_to_opencode(args.dry_run)
    elif args.codex:
        setup.add_to_codex(args.dry_run)
    elif args.claude:
        setup.add_to_claude_desktop(args.dry_run)


if __name__ == '__main__':
    main()