#!/usr/bin/env python3
"""
CogniSort MCP Setup Script

Configures MCP integration with OpenCode, Codex, and Claude Desktop.

Usage:
    python3 setup.py --all
    python3 setup.py --status
    python3 setup.py --opencode
"""

import argparse
import json
import sys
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

    def __init__(self, dry_run=False):
        self.dry_run = dry_run

    def detect_assistants(self) -> dict:
        assistants = {
            'opencode': self._detect_opencode(),
            'codex': self._detect_codex(),
            'claude_desktop': self._detect_claude_desktop()
        }
        return assistants

    def _detect_opencode(self):
        config_path = Path.home() / '.config' / 'opencode' / 'opencode.json'
        return {'found': config_path.exists(), 'path': str(config_path), 'type': 'json', 'key': 'mcp'}

    def _detect_codex(self):
        config_path = Path.home() / '.codex' / 'config.toml'
        return {'found': config_path.exists(), 'path': str(config_path), 'type': 'toml'}

    def _detect_claude_desktop(self):
        possible_paths = [
            Path.home() / 'Library' / 'Application Support' / 'Claude' / 'claude_desktop_config.json',
            Path.home() / '.config' / 'Claude' / 'claude_desktop_config.json',
        ]
        for path in possible_paths:
            if path.exists():
                return {'found': True, 'path': str(path), 'type': 'json'}
        return {'found': False, 'path': str(possible_paths[0]), 'type': 'json'}

    def check_configured(self, assistant: str) -> bool:
        config = self.detect_assistants()[assistant]
        if not config['found']:
            return False
        try:
            with open(config['path'], 'r') as f:
                content = f.read() if config['type'] == 'toml' else json.load(f)
            if config['type'] == 'toml':
                return self.MCP_SERVER_NAME in content
            return self.MCP_SERVER_NAME in content.get('mcp', {})
        except:
            return False

    def add_to_opencode(self, dry_run=False) -> bool:
        config = self._detect_opencode()
        if not config['found']:
            print_status(f"OpenCode config not found", 'warn')
            return False
        try:
            with open(config['path'], 'r') as f:
                data = json.load(f)
            if 'mcp' not in data:
                data['mcp'] = {}
            if self.MCP_SERVER_NAME in data['mcp']:
                print_status("Already configured in OpenCode", 'skip')
                return True
            data['mcp'][self.MCP_SERVER_NAME] = {"command": ["python3", str(self.SERVER_PATH)], "type": "local"}
            if dry_run:
                print_status(f"Would add to OpenCode", 'info')
                return True
            with open(config['path'], 'w') as f:
                json.dump(data, f, indent=2)
            print_status("Added to OpenCode config", 'ok')
            return True
        except Exception as e:
            print_status(f"Failed: {e}", 'error')
            return False

    def add_to_codex(self, dry_run=False) -> bool:
        config = self._detect_codex()
        if not config['found']:
            print_status(f"Codex config not found", 'warn')
            return False
        try:
            with open(config['path'], 'r') as f:
                content = f.read()
            if self.MCP_SERVER_NAME in content:
                print_status("Already configured in Codex", 'skip')
                return True
            new_entry = f'\n[mcp_servers.{self.MCP_SERVER_NAME}]\nargs = ["{self.SERVER_PATH}"]\ncommand = "python3"\n'
            if dry_run:
                print_status(f"Would add to Codex", 'info')
                return True
            with open(config['path'], 'a') as f:
                f.write(new_entry)
            print_status("Added to Codex config", 'ok')
            return True
        except Exception as e:
            print_status(f"Failed: {e}", 'error')
            return False

    def add_to_claude_desktop(self, dry_run=False) -> bool:
        config = self._detect_claude_desktop()
        if not config['found']:
            parent = Path(config['path']).parent
            parent.mkdir(parents=True, exist_ok=True)
        try:
            if Path(config['path']).exists():
                with open(config['path'], 'r') as f:
                    data = json.load(f)
            else:
                data = {"mcpServers": {}}
            if 'mcpServers' not in data:
                data['mcpServers'] = {}
            if self.MCP_SERVER_NAME in data.get('mcpServers', {}):
                print_status("Already configured in Claude Desktop", 'skip')
                return True
            data['mcpServers'][self.MCP_SERVER_NAME] = {"command": "python3", "args": [str(self.SERVER_PATH)], "env": {}}
            if dry_run:
                print_status(f"Would add to Claude Desktop", 'info')
                return True
            with open(config['path'], 'w') as f:
                json.dump(data, f, indent=2)
            print_status("Added to Claude Desktop config", 'ok')
            return True
        except Exception as e:
            print_status(f"Failed: {e}", 'error')
            return False

    def show_status(self):
        print(f"\n{Colors.BOLD}CogniSort MCP Configuration Status{Colors.END}")
        print(f"Server: {self.SERVER_PATH}\n")
        assistants = self.detect_assistants()
        for name, config in assistants.items():
            if config['found']:
                configured = self.check_configured(name)
                status = f"{Colors.GREEN}Configured{Colors.END}" if configured else f"{Colors.YELLOW}Not configured{Colors.END}"
                print(f"  {name.replace('_', ' ').title()}: {status}")
            else:
                print(f"  {name.replace('_', ' ').title()}: {Colors.RED}Not found{Colors.END}")


def main():
    parser = argparse.ArgumentParser(description='CogniSort MCP Setup')
    parser.add_argument('--all', action='store_true', help='Configure all detected assistants')
    parser.add_argument('--opencode', action='store_true', help='Configure OpenCode')
    parser.add_argument('--codex', action='store_true', help='Configure Codex')
    parser.add_argument('--claude', action='store_true', help='Configure Claude Desktop')
    parser.add_argument('--status', action='store_true', help='Show configuration status')
    parser.add_argument('--dry-run', action='store_true', help='Preview changes without applying')
    args = parser.parse_args()

    setup = MCPSetup(dry_run=args.dry_run)

    if args.status:
        setup.show_status()
    elif args.all:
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
    else:
        parser.print_help()


if __name__ == '__main__':
    main()