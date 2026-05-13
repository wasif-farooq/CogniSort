# AI File Organizer MCP Server

An MCP (Model Context Protocol) server that provides file metadata for AI analysis, then executes organization plans. Uses OpenCode's AI session instead of separate API keys.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Setup with OpenCode, Codex, and Claude Desktop
python3 setup.py --all
```

## Prerequisites

- Python 3.8+
- One of: OpenCode, Codex, or Claude Desktop installed

## Features

- **Batch Analysis** - Scan folders, get file previews for AI to analyze
- **Smart Previews** - Text shows content, images show dimensions, binaries show type
- **Plan Execution** - Move files to AI-suggested folders
- **Duplicate Handling** - Auto-renames duplicate filenames
- **Undo Support** - Revert operations anytime
- **Safety** - Never moves hidden files, skips protected folders

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure AI Assistants

```bash
# Interactive setup (recommended)
python3 setup.py

# Or configure specific assistant
python3 setup.py --opencode
python3 setup.py --codex
python3 setup.py --claude
```

Available options:
- `--all` - Configure all detected assistants
- `--status` - Show current configuration
- `--remove` - Remove MCP from all assistants
- `--dry-run` - Preview changes without applying

## Available MCP Tools

### analyze_files

Scan a folder and return file metadata with previews.

```python
analyze_files(folder_path="~/Downloads")
```

### analyze_single_file

Analyze a single file in detail.

```python
analyze_single_file(file_path="~/Documents/invoice.pdf")
```

### execute_organization

Execute the organization plan after user approval.

```python
execute_organization(
    folder_path="~/Downloads",
    plan=[
        {"file": "invoice.pdf", "folder": "Invoices"},
        {"file": "photo.jpg", "folder": "Images"}
    ]
)
```

### undo_organization

Undo the last file move operation.

### undo_all_operations

Undo all file moves in this session.

## User Workflow

```
1. USER: "organize Downloads"

2. OPENCODE calls analyze_files
   → Returns file list with previews

3. OPENCODE AI analyzes:
   "Based on file contents:
   
   📁 Invoices/ → invoice.pdf
   📁 Images/    → photo.jpg
   
   Say 'go' to execute."

4. USER: "go"

5. OPENCODE calls execute_organization

6. ✅ Files moved!
```

## Requirements

```
mcp>=1.0.0
python-magic>=0.4.27
```

## Testing

```bash
python3 -m pytest tests/
```

## Project Structure

```
fileOrganizerMcp/
├── server.py          # MCP server implementation
├── setup.py          # Setup script for AI assistants
├── requirements.txt  # Python dependencies
├── README.md         # This file
├── .gitignore        # Git ignore rules
└── tests/             # Test files
```

## License

MIT