#!/usr/bin/env python3
"""
AI-Powered File Organizer MCP Server

An MCP server that provides file metadata for AI analysis,
then executes the user's organization plan.

Workflow:
1. User asks OpenCode to organize a folder
2. OpenCode calls analyze_files → gets file list with previews
3. OpenCode AI analyzes content, shows user a plan
4. User says "go"
5. OpenCode calls execute_organization → files are moved

This design uses OpenCode's AI session instead of separate API calls.
"""

import os
import sys
import json
import hashlib
import mimetypes
from pathlib import Path
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, field

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
except ImportError:
    print("Error: MCP SDK not installed. Run: pip install mcp", file=sys.stderr)
    sys.exit(1)

try:
    import magic
except ImportError:
    magic = None


@dataclass
class FileInfo:
    name: str
    path: str
    extension: str
    size_mb: float
    mime_type: str
    modified: str
    preview: str
    file_hash: str


@dataclass
class FileMove:
    file: str
    folder: str


@dataclass
class MoveResult:
    from_path: str
    to_path: str
    success: bool
    error: Optional[str] = None


class FileAnalyzer:
    """Analyzes files to extract metadata and content previews."""

    MAX_PREVIEW_LENGTH = 2000
    BINARY_EXTENSIONS = {
        '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ico', '.webp',
        '.mp3', '.wav', '.ogg', '.flac', '.mp4', '.avi', '.mov', '.mkv',
        '.zip', '.tar', '.gz', '.rar', '.7z',
        '.exe', '.dll', '.so', '.dylib',
        '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'
    }
    TEXT_EXTENSIONS = {
        '.txt', '.md', '.py', '.js', '.ts', '.java', '.c', '.cpp',
        '.h', '.rs', '.go', '.html', '.css', '.json', '.xml', '.csv',
        '.yaml', '.yml', '.sql', '.sh', '.bash', '.zsh', '.ini', '.cfg',
        '.log', '.rst', '.tex', '.r', '.scala', '.kt', '.swift'
    }

    def __init__(self):
        if magic is None:
            self._mime = mimetypes.MimeTypes()
        else:
            self._mime = magic.Magic(mime=True)

    def read_file_preview(self, file_path: str) -> str:
        """Read file preview (text files) or return binary indicator."""
        try:
            ext = Path(file_path).suffix.lower()
            if ext in self.BINARY_EXTENSIONS:
                return self._get_binary_preview(file_path, ext)

            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(self.MAX_PREVIEW_LENGTH)
                return content.strip() if content else "[Empty file]"
        except Exception as e:
            return f"[Cannot read: {str(e)}]"

    def _get_binary_preview(self, file_path: str, ext: str) -> str:
        """Generate useful preview for binary files."""
        try:
            stats = Path(file_path).stat()
            size_kb = stats.st_size / 1024
            size_str = f"{size_kb:.1f}KB" if size_kb < 1024 else f"{size_kb/1024:.1f}MB"

            image_dims = self._try_get_image_dimensions(file_path)
            if image_dims:
                return f"[Binary {ext.replace('.', '').upper()} image - {image_dims} - {size_str}]"

            return f"[Binary {ext.replace('.', '').upper()} file - {size_str}]"
        except:
            return f"[Binary file - {ext}]"

    def _try_get_image_dimensions(self, file_path: str) -> Optional[str]:
        """Try to get image dimensions from common formats."""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(32)

            if header.startswith(b'\x89PNG\r\n\x1a\n'):
                w = int.from_bytes(header[16:20], 'big')
                h = int.from_bytes(header[20:24], 'big')
                return f"{w}x{h}"
            elif header.startswith(b'\xff\xd8\xff'):
                return "[JPEG]"
            elif header[:2] == b'BM':
                w = int.from_bytes(header[18:22], 'little')
                h = int.from_bytes(header[22:26], 'little')
                return f"{w}x{h}"

            return None
        except:
            return None

    def analyze_file(self, file_path: str) -> FileInfo:
        """Analyze a single file and return metadata."""
        path = Path(file_path)
        stats = path.stat()

        ext = path.suffix.lower()
        size_mb = stats.st_size / (1024 * 1024)
        modified = datetime.fromtimestamp(stats.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

        if magic:
            try:
                mime_type = self._mime.from_file(file_path) or 'unknown'
            except:
                mime_type = mimetypes.guess_type(file_path)[0] or 'unknown'
        else:
            mime_type = mimetypes.guess_type(file_path)[0] or 'unknown'

        preview = self.read_file_preview(file_path)
        file_hash = self._compute_hash(file_path)

        return FileInfo(
            name=path.name,
            path=str(path.resolve()),
            extension=ext,
            size_mb=round(size_mb, 2),
            mime_type=mime_type,
            modified=modified,
            preview=preview[:self.MAX_PREVIEW_LENGTH],
            file_hash=file_hash
        )

    def _compute_hash(self, file_path: str) -> str:
        """Compute SHA256 hash of file for caching."""
        hasher = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception:
            return hashlib.sha256(file_path.encode()).hexdigest()


class FileOrganizer:
    """Handles file organization operations."""

    SKIP_PATTERNS = {'.DS_Store', 'Thumbs.db', 'desktop.ini'}
    PROTECTED_FOLDERS = {'.git', '.svn', '.hg', '__pycache__', 'node_modules'}

    def __init__(self):
        self.analyzer = FileAnalyzer()
        self.actions_log: list = []

    def analyze_folder(self, folder_path: str, max_files: int = 100) -> dict:
        """Analyze all files in a folder, returning metadata for AI to process."""
        target_path = Path(folder_path).resolve()

        if not target_path.exists():
            return {'error': f'Folder not found: {folder_path}'}

        if not target_path.is_dir():
            return {'error': f'Not a directory: {folder_path}'}

        files = []
        skipped = []

        for item in target_path.iterdir():
            if item.is_file():
                if item.name in self.SKIP_PATTERNS or item.name.startswith('.'):
                    skipped.append({
                        'name': item.name,
                        'reason': 'hidden or system file'
                    })
                    continue

                if item.name in self.PROTECTED_FOLDERS:
                    skipped.append({
                        'name': item.name,
                        'reason': 'protected folder'
                    })
                    continue

                try:
                    file_info = self.analyzer.analyze_file(str(item))
                    files.append({
                        'name': file_info.name,
                        'path': file_info.path,
                        'extension': file_info.extension,
                        'size_mb': file_info.size_mb,
                        'mime_type': file_info.mime_type,
                        'modified': file_info.modified,
                        'preview': file_info.preview,
                        'file_type': self._categorize(file_info)
                    })
                except Exception as e:
                    skipped.append({
                        'name': item.name,
                        'reason': f'error: {str(e)}'
                    })

                if len(files) >= max_files:
                    break

        return {
            'folder': str(target_path),
            'total_files': len(files),
            'skipped_count': len(skipped),
            'files': files,
            'skipped': skipped
        }

    def _categorize(self, file_info: FileInfo) -> str:
        """Categorize file for AI context."""
        ext = file_info.extension.lower()

        if ext in FileAnalyzer.TEXT_EXTENSIONS:
            return 'text'
        elif ext in FileAnalyzer.BINARY_EXTENSIONS:
            return 'binary'
        elif ext in ['.pdf', '.doc', '.docx']:
            return 'document'
        else:
            return 'unknown'

    def analyze_single_file(self, file_path: str) -> dict:
        """Analyze a single file for individual AI processing."""
        path = Path(file_path)

        if not path.exists():
            return {'error': f'File not found: {file_path}'}

        if path.name in self.SKIP_PATTERNS or path.name.startswith('.'):
            return {'error': 'Skipped: hidden or system file'}

        file_info = self.analyzer.analyze_file(file_path)

        return {
            'name': file_info.name,
            'path': file_info.path,
            'extension': file_info.extension,
            'size_mb': file_info.size_mb,
            'mime_type': file_info.mime_type,
            'modified': file_info.modified,
            'preview': file_info.preview,
            'file_type': self._categorize(file_info)
        }

    def execute_organization(self, folder_path: str, plan: list) -> dict:
        """Execute a planned organization - moves files to specified folders."""
        target_path = Path(folder_path).resolve()

        if not target_path.exists():
            return {'error': f'Folder not found: {folder_path}'}

        if not target_path.is_dir():
            return {'error': f'Not a directory: {folder_path}'}

        moved = []
        errors = []
        created_folders = set()
        skipped_duplicates = []

        for item in plan:
            file_name = item.get('file', '')
            folder_name = item.get('folder', '')

            if not file_name or not folder_name:
                errors.append({
                    'file': file_name or 'unknown',
                    'error': 'Missing file or folder name'
                })
                continue

            source_path = target_path / file_name

            if not source_path.exists():
                errors.append({
                    'file': file_name,
                    'error': 'File not found in folder'
                })
                continue

            dest_folder = target_path / folder_name
            if folder_name not in created_folders:
                dest_folder.mkdir(exist_ok=True)
                created_folders.add(folder_name)

            dest_path = dest_folder / file_name

            if dest_path.exists():
                stem = Path(file_name).stem
                ext = Path(file_name).suffix
                counter = 1
                while dest_path.exists():
                    dest_path = dest_folder / f"{stem}_{counter}{ext}"
                    counter += 1

                skipped_duplicates.append({
                    'original': file_name,
                    'renamed_to': dest_path.name
                })

            try:
                source_path.rename(dest_path)
                moved.append({
                    'from': str(source_path),
                    'to': str(dest_path),
                    'folder': folder_name
                })
                self.actions_log.append({
                    'timestamp': datetime.now().isoformat(),
                    'from': str(source_path),
                    'to': str(dest_path)
                })
            except Exception as e:
                errors.append({
                    'file': file_name,
                    'error': str(e)
                })

        return {
            'success': len(errors) == 0,
            'total_planned': len(plan),
            'moved_count': len(moved),
            'error_count': len(errors),
            'moved': moved,
            'errors': errors,
            'skipped_duplicates': skipped_duplicates,
            'created_folders': list(created_folders)
        }

    def undo_last_operation(self) -> dict:
        """Undo the last file organization operation."""
        if not self.actions_log:
            return {'error': 'No operations to undo'}

        last_action = self.actions_log.pop()
        current_path = Path(last_action['to'])
        original_path = Path(last_action['from'])

        if not current_path.exists():
            return {'error': 'Cannot undo: file no longer exists at destination'}

        try:
            current_path.rename(original_path)
            return {
                'success': True,
                'undone_from': last_action['to'],
                'restored_to': last_action['from']
            }
        except Exception as e:
            return {'error': f'Undo failed: {str(e)}'}

    def undo_all(self) -> dict:
        """Undo all file organization operations."""
        if not self.actions_log:
            return {'error': 'No operations to undo', 'undone_count': 0}

        undone = []
        errors = []

        while self.actions_log:
            last_action = self.actions_log.pop()
            current_path = Path(last_action['to'])
            original_path = Path(last_action['from'])

            if current_path.exists():
                try:
                    current_path.rename(original_path)
                    undone.append(last_action['to'])
                except Exception as e:
                    errors.append({
                        'from': last_action['to'],
                        'error': str(e)
                    })

        return {
            'success': len(errors) == 0,
            'undone_count': len(undone),
            'undone_files': undone,
            'errors': errors
        }


class MCPServer:
    """MCP Server implementation for file organization."""

    def __init__(self):
        self.server = Server("ai-file-organizer")
        self.organizer = FileOrganizer()

        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            return [
                Tool(
                    name="analyze_files",
                    description="Scan a folder and return file metadata with previews. Use this when user wants to organize a folder - the AI analyzes these previews to suggest an organization plan.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "folder_path": {
                                "type": "string",
                                "description": "Path to the folder containing files to analyze"
                            },
                            "max_files": {
                                "type": "integer",
                                "description": "Maximum number of files to analyze (default: 100)",
                                "default": 100
                            }
                        },
                        "required": ["folder_path"]
                    }
                ),
                Tool(
                    name="analyze_single_file",
                    description="Analyze a single file and return its metadata with content preview. Use for detailed analysis of specific files.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to the file to analyze"
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                Tool(
                    name="execute_organization",
                    description="Execute the file organization plan. After AI shows user the plan and user approves, call this to move files to their designated folders.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "folder_path": {
                                "type": "string",
                                "description": "Path to the folder containing files"
                            },
                            "plan": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "file": {
                                            "type": "string",
                                            "description": "File name (not full path)"
                                        },
                                        "folder": {
                                            "type": "string",
                                            "description": "Destination folder name"
                                        }
                                    },
                                    "required": ["file", "folder"]
                                },
                                "description": "List of file-to-folder mappings"
                            }
                        },
                        "required": ["folder_path", "plan"]
                    }
                ),
                Tool(
                    name="undo_organization",
                    description="Undo the last file organization operation (move files back to original locations)",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="undo_all_operations",
                    description="Undo all file organization operations performed in this session",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                )
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> list[TextContent]:
            return await self._handle_tool(name, arguments)

    async def _handle_tool(self, name: str, arguments: dict) -> list[TextContent]:
        """Handle tool execution."""
        if name == "analyze_files":
            folder_path = arguments.get("folder_path")
            max_files = arguments.get("max_files", 100)

            if not folder_path:
                return [TextContent(type="text", text="Error: folder_path is required")]

            result = self.organizer.analyze_folder(folder_path, max_files)
            output = self._format_analyze_files_output(result)
            return [TextContent(type="text", text=output)]

        elif name == "analyze_single_file":
            file_path = arguments.get("file_path")

            if not file_path:
                return [TextContent(type="text", text="Error: file_path is required")]

            result = self.organizer.analyze_single_file(file_path)
            output = self._format_single_file_output(result)
            return [TextContent(type="text", text=output)]

        elif name == "execute_organization":
            folder_path = arguments.get("folder_path")
            plan = arguments.get("plan", [])

            if not folder_path:
                return [TextContent(type="text", text="Error: folder_path is required")]

            if not plan:
                return [TextContent(type="text", text="Error: plan is required (list of file-folder mappings)")]

            result = self.organizer.execute_organization(folder_path, plan)
            output = self._format_execution_output(result)
            return [TextContent(type="text", text=output)]

        elif name == "undo_organization":
            result = self.organizer.undo_last_operation()
            if 'error' in result:
                return [TextContent(type="text", text=f"Error: {result['error']}")]
            return [TextContent(type="text", text=self._format_undo_output(result))]

        elif name == "undo_all_operations":
            result = self.organizer.undo_all()
            if 'error' in result:
                return [TextContent(type="text", text=f"Error: {result['error']}")]
            return [TextContent(type="text", text=self._format_undo_all_output(result))]

        return [TextContent(type="text", text=f"Unknown tool: {name}")]

    def _format_analyze_files_output(self, result: dict) -> str:
        """Format analyze_files output."""
        if 'error' in result:
            return f"Error: {result['error']}"

        output = []
        output.append(f"📁 Folder: {result['folder']}")
        output.append(f"📊 Files found: {result['total_files']}")

        if result.get('skipped_count', 0) > 0:
            output.append(f"⏭️  Skipped: {result['skipped_count']} hidden/system files")

        output.append("")
        output.append("Files:")
        output.append("─" * 60)

        for f in result['files']:
            preview = f['preview'][:80].replace('\n', ' ')
            if len(f['preview']) > 80:
                preview += "..."

            output.append(f"📄 {f['name']}")
            output.append(f"   Type: {f['file_type']} | Size: {f['size_mb']} MB | {f['extension']}")
            output.append(f"   Preview: {preview}")
            output.append("")

        return "\n".join(output)

    def _format_single_file_output(self, result: dict) -> str:
        """Format analyze_single_file output."""
        if 'error' in result:
            return f"Error: {result['error']}"

        output = []
        output.append(f"📄 File: {result['name']}")
        output.append(f"   Path: {result['path']}")
        output.append(f"   Size: {result['size_mb']} MB")
        output.append(f"   Type: {result['mime_type']}")
        output.append(f"   Modified: {result['modified']}")
        output.append(f"   Category: {result['file_type']}")
        output.append("")
        output.append("Preview:")
        output.append("─" * 40)
        output.append(result['preview'])

        return "\n".join(output)

    def _format_execution_output(self, result: dict) -> str:
        """Format execute_organization output."""
        if 'error' in result:
            return f"Error: {result['error']}"

        output = []

        if result['success']:
            output.append(f"✅ Organization complete!")
        else:
            output.append(f"⚠️  Organization completed with errors")

        output.append(f"   Moved: {result['moved_count']}/{result['total_planned']} files")

        if result.get('created_folders'):
            output.append(f"   📁 Created folders: {', '.join(result['created_folders'])}")

        if result.get('skipped_duplicates'):
            output.append(f"   🔄 Renamed duplicates:")
            for d in result['skipped_duplicates']:
                output.append(f"      • {d['original']} → {d['renamed_to']}")

        if result['moved']:
            output.append("")
            output.append("Moved files:")
            for m in result['moved']:
                output.append(f"   • {Path(m['from']).name} → {m['folder']}/")

        if result.get('errors'):
            output.append("")
            output.append("❌ Errors:")
            for e in result['errors']:
                output.append(f"   • {e['file']}: {e['error']}")

        return "\n".join(output)

    def _format_undo_output(self, result: dict) -> str:
        """Format undo output."""
        return f"✅ Undone: moved back to {result['restored_to']}"

    def _format_undo_all_output(self, result: dict) -> str:
        """Format undo all output."""
        output = []
        output.append(f"✅ Undone {result['undone_count']} operations")

        if result.get('undone_files'):
            output.append("Restored files:")
            for f in result['undone_files']:
                output.append(f"   • {f}")

        if result.get('errors'):
            output.append("")
            output.append("⚠️ Errors during undo:")
            for e in result['errors']:
                output.append(f"   • {e['from']}: {e['error']}")

        return "\n".join(output)

    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as streams:
            await self.server.run(
                streams[0],
                streams[1],
                self.server.create_initialization_options()
            )


async def main():
    server = MCPServer()
    await server.run()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())