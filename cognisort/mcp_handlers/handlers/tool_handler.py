"""Tool handler for processing MCP tool calls."""

import logging
from pathlib import Path
from typing import Any, Dict

from mcp.types import TextContent

from cognisort.core.interfaces.file_analyzer import IFileAnalyzer
from cognisort.core.interfaces.file_organizer import IFileOrganizer
from cognisort.core.models.move_plan import MovePlan


class ToolHandler:
    """Handles MCP tool calls with proper logging and error handling."""

    def __init__(self, organizer: IFileOrganizer, analyzer: IFileAnalyzer):
        """
        Initialize the tool handler.

        Args:
            organizer: File organizer instance
            analyzer: File analyzer instance
        """
        self._logger = logging.getLogger(__name__)
        self._organizer = organizer
        self._analyzer = analyzer

    async def handle(self, tool_name: str, arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Handle an MCP tool call.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments

        Returns:
            List of TextContent responses
        """
        self._logger.info(f"Handling tool call: {tool_name}")

        try:
            if tool_name == "analyze_files":
                return await self._handle_analyze_files(arguments)
            elif tool_name == "analyze_single_file":
                return await self._handle_analyze_single_file(arguments)
            elif tool_name == "execute_organization":
                return await self._handle_execute_organization(arguments)
            elif tool_name == "undo_organization":
                return await self._handle_undo_organization()
            elif tool_name == "undo_all_operations":
                return await self._handle_undo_all()
            else:
                return [self._error_response(f"Unknown tool: {tool_name}")]

        except Exception as e:
            self._logger.error(f"Error handling {tool_name}: {e}", exc_info=True)
            return [self._error_response(f"Error: {str(e)}")]

    async def _handle_analyze_files(self, args: dict) -> list[TextContent]:
        """Handle analyze_files tool."""
        folder_path = args.get("folder_path")
        max_files = args.get("max_files", 100)

        if not folder_path:
            return [self._error_response("folder_path is required")]

        self._logger.info(f"Analyzing folder: {folder_path}")

        analysis = self._organizer.analyze_folder(folder_path, max_files)

        return [TextContent(
            type="text",
            text=self._format_folder_analysis(analysis)
        )]

    async def _handle_analyze_single_file(self, args: dict) -> list[TextContent]:
        """Handle analyze_single_file tool."""
        file_path = args.get("file_path")

        if not file_path:
            return [self._error_response("file_path is required")]

        self._logger.info(f"Analyzing file: {file_path}")

        file_info = self._organizer.analyze_file(file_path)

        return [TextContent(
            type="text",
            text=self._format_file_info(file_info)
        )]

    async def _handle_execute_organization(self, args: dict) -> list[TextContent]:
        """Handle execute_organization tool."""
        folder_path = args.get("folder_path")
        plan_data = args.get("plan", [])

        if not folder_path:
            return [self._error_response("folder_path is required")]

        if not plan_data:
            return [self._error_response("plan is required")]

        # Convert plan data to MovePlan objects
        plan = [
            MovePlan(file_name=item["file"], destination_folder=item["folder"])
            for item in plan_data
        ]

        self._logger.info(f"Executing organization: {len(plan)} files")

        result = self._organizer.execute_plan(folder_path, plan)

        return [TextContent(
            type="text",
            text=self._format_organization_result(result)
        )]

    async def _handle_undo_organization(self) -> list[TextContent]:
        """Handle undo_organization tool."""
        if not self._organizer.can_undo():
            return [self._error_response("No operations to undo")]

        self._logger.info("Undoing last operation")

        result = self._organizer.undo_all()

        return [TextContent(
            type="text",
            text=self._format_undo_result(result)
        )]

    async def _handle_undo_all(self) -> list[TextContent]:
        """Handle undo_all_operations tool."""
        if not self._organizer.can_undo():
            return [self._error_response("No operations to undo")]

        self._logger.info("Undoing all operations")

        result = self._organizer.undo_all()

        return [TextContent(
            type="text",
            text=self._format_undo_result(result)
        )]

    def _format_folder_analysis(self, analysis) -> str:
        """Format folder analysis output."""
        output = []
        output.append(f"📁 Folder: {analysis.folder}")
        output.append(f"📊 Files found: {analysis.total_files}")

        if analysis.skipped_count > 0:
            output.append(f"⏭️  Skipped: {analysis.skipped_count} hidden/system files")

        output.append("")
        output.append("Files:")
        output.append("─" * 60)

        for f in analysis.files:
            preview = f.preview[:80].replace('\n', ' ')
            if len(f.preview) > 80:
                preview += "..."

            output.append(f"📄 {f.name}")
            output.append(f"   Type: {f.category.value} | Size: {f.size_mb} MB | {f.extension}")
            output.append(f"   Preview: {preview}")
            output.append("")

        return "\n".join(output)

    def _format_file_info(self, file_info) -> str:
        """Format file info output."""
        output = []
        output.append(f"📄 File: {file_info.name}")
        output.append(f"   Path: {file_info.path}")
        output.append(f"   Size: {file_info.size_mb} MB")
        output.append(f"   Type: {file_info.mime_type}")
        output.append(f"   Modified: {file_info.modified}")
        output.append(f"   Category: {file_info.category.value}")
        output.append("")
        output.append("Preview:")
        output.append("─" * 40)
        output.append(file_info.preview)

        return "\n".join(output)

    def _format_organization_result(self, result) -> str:
        """Format organization result output."""
        output = []

        if result.success:
            output.append("✅ Organization complete!")
        else:
            output.append("⚠️  Organization completed with errors")

        output.append(f"   Moved: {result.moved_count}/{result.total_planned} files")

        if result.created_folders:
            output.append(f"   📁 Created folders: {', '.join(result.created_folders)}")

        if result.skipped_duplicates:
            output.append(f"   🔄 Renamed duplicates:")
            for d in result.skipped_duplicates:
                output.append(f"      • {d['original']} → {d['renamed_to']}")

        if result.moved:
            output.append("")
            output.append("Moved files:")
            for m in result.moved:
                if m.success:
                    output.append(f"   • {Path(m.from_path).name} → {Path(m.to_path).parent.name}/")

        if result.errors:
            output.append("")
            output.append("❌ Errors:")
            for e in result.errors:
                output.append(f"   • {e['file']}: {e['error']}")

        return "\n".join(output)

    def _format_undo_result(self, result: dict) -> str:
        """Format undo result output."""
        output = []

        if "error" in result:
            return f"❌ Error: {result['error']}"

        output.append(f"✅ Undone {result.get('undone_count', 0)} operations")

        if result.get('undone_files'):
            output.append("Restored files:")
            for f in result['undone_files']:
                output.append(f"   • {f}")

        if result.get('errors'):
            output.append("")
            output.append("⚠️ Errors during undo:")
            for e in result['errors']:
                output.append(f"   • {e.get('from', 'unknown')}: {e.get('error', 'unknown')}")

        return "\n".join(output)

    def _error_response(self, message: str) -> TextContent:
        """Create an error response."""
        return TextContent(type="text", text=f"Error: {message}")