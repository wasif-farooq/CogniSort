"""MCP server wrapper for CogniSort."""

import logging
from typing import Optional

try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp.types import Tool, TextContent
except ImportError as e:
    import sys
    print(f"Error: MCP SDK not installed - {e}", file=sys.stderr)
    print(f"Python path: {sys.path}", file=sys.stderr)
    sys.exit(1)

from cognisort.core.interfaces.file_analyzer import IFileAnalyzer
from cognisort.core.interfaces.file_organizer import IFileOrganizer
from cognisort.core.services import FileAnalyzer, FileOrganizer
from cognisort.config.settings import Settings
from cognisort.mcp_handlers.handlers import ToolFactory, ToolHandler


class MCPServerWrapper:
    """
    MCP server wrapper for CogniSort.

    Sets up the MCP server with proper initialization and tool registration.
    """

    def __init__(
        self,
        organizer: Optional[IFileOrganizer] = None,
        analyzer: Optional[IFileAnalyzer] = None,
    ):
        """
        Initialize the MCP server wrapper.

        Args:
            organizer: Optional file organizer. If not provided, creates default.
            analyzer: Optional file analyzer. If not provided, creates default.
        """
        self._logger = logging.getLogger(__name__)

        # Initialize settings
        self._settings = Settings.get_instance()

        # Initialize components
        self._analyzer = analyzer or FileAnalyzer(self._settings)
        self._organizer = organizer or FileOrganizer(self._analyzer)

        # Create MCP server
        self._server = Server("cognisort")

        # Create tool handler
        self._tool_handler = ToolHandler(self._organizer, self._analyzer)

        # Register tools
        self._register_tools()

        self._logger.info("MCP server wrapper initialized")

    def _register_tools(self) -> None:
        """Register MCP tools with the server."""

        @self._server.list_tools()
        async def list_tools() -> list[Tool]:
            self._logger.debug("Listing available tools")
            return ToolFactory.create_tools()

        @self._server.call_tool()
        async def call_tool(name: str, arguments: dict) -> list[TextContent]:
            self._logger.debug(f"Tool called: {name}")
            return await self._tool_handler.handle(name, arguments)

        self._logger.info("Tools registered successfully")

    async def run(self) -> None:
        """Run the MCP server."""
        self._logger.info("Starting CogniSort MCP server...")

        async with stdio_server() as streams:
            await self._server.run(
                streams[0],
                streams[1],
                self._server.create_initialization_options()
            )