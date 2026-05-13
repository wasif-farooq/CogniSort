# CogniSort - AI-Powered File Organizer MCP Server

An MCP (Model Context Protocol) server that intelligently organizes files using AI to analyze content. Uses OpenCode's AI session - no separate API keys needed.

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd fileOrganizerMcp

# Install
pip install -e .

# Setup MCP integrations
python3 setup.py --all

# Or use the CLI
./bin/cognisort setup --all
```

### Usage

```bash
# Start MCP server
cognisort run

# Configure integrations
cognisort setup --all        # Setup all
cognisort setup --opencode   # Setup OpenCode only

# Check status
cognisort setup --status
```

## Commands

| Command | Description |
|---------|-------------|
| `cognisort` | Show help |
| `cognisort --version` | Show version |
| `cognisort run` | Start MCP server |
| `cognisort run --debug` | Start with debug logging |
| `cognisort setup` | Interactive setup (menu) |
| `cognisort setup --all` | Auto-setup all available assistants |
| `cognisort setup --opencode` | Setup OpenCode only |
| `cognisort setup --status` | Show configuration status |

## User Workflow

1. **Install**: `pip install -e .`
2. **Setup**: `cognisort setup --all`
3. **Use via AI Assistant**:
   ```
   "organize my Downloads folder"
   ```
4. **AI analyzes** and shows you a plan
5. **You approve** - files get organized!

## How It Works

This server is designed to work with AI assistants (OpenCode, Codex, Claude Desktop):

1. **User** asks AI to organize a folder
2. **AI** calls `analyze_files` → gets file list with previews
3. **AI** analyzes content, shows user a plan
4. **User** reviews and says "go"
5. **AI** calls `execute_organization` → files are moved

## Configuration Files

- OpenCode: `~/.config/opencode/opencode.json`
- Codex: `~/.codex/config.toml`
- Claude Desktop: `~/Library/Application Support/Claude/claude_desktop_config.json`

## Requirements

```
Python 3.8+
mcp>=1.0.0
python-magic>=0.4.27
```

## Development

```bash
# Install in development mode
pip install -e .

# Run tests
python3 -m pytest tests/

# Run CLI
./bin/cognisort --help

# Run server
./bin/cognisort run
```

## Project Structure

```
fileOrganizerMcp/
├── bin/
│   └── cognisort           # CLI wrapper
├── cognisort/
│   ├── cli.py              # CLI interface
│   ├── main.py            # MCP server entry
│   ├── config/            # Configuration
│   ├── core/              # Core business logic
│   ├── mcp_handlers/      # MCP handlers
│   ├── logger_config/     # Logging
│   └── utils/             # Utilities
├── setup.py                # MCP setup script
├── pyproject.toml         # Package config
└── README.md
```

## License

MIT