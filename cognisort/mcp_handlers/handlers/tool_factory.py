"""Tool factory for creating MCP tools."""

from typing import List

try:
    from mcp.types import Tool
except ImportError:
    Tool = None


class ToolFactory:
    """Factory for creating MCP tool definitions."""

    @staticmethod
    def create_tools() -> List[Tool]:
        """
        Create all MCP tool definitions.

        Returns:
            List of Tool objects
        """
        if Tool is None:
            raise ImportError("MCP SDK not installed. Run: pip install mcp")

        return [
            Tool(
                name="analyze_files",
                description=(
                    "Scan a folder and return file metadata with previews. "
                    "Use this when user wants to organize a folder - "
                    "the AI analyzes these previews to suggest an organization plan."
                ),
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
                description=(
                    "Analyze a single file and return its metadata with content preview. "
                    "Use for detailed analysis of specific files."
                ),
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
                description=(
                    "Execute the file organization plan. "
                    "After AI shows user the plan and user approves, "
                    "call this to move files to their designated folders."
                ),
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
                description=(
                    "Undo the last file organization operation. "
                    "Moves the file back to its original location."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {}
                }
            ),
            Tool(
                name="undo_all_operations",
                description=(
                    "Undo all file organization operations performed in this session. "
                    "Moves all files back to their original locations."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {}
                }
            ),
        ]