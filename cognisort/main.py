#!/usr/bin/env python3
"""
CogniSort - AI-Powered File Organizer MCP Server

Main entry point for the MCP server.
"""

# FIRST: Fix path before any other imports
import sys
from pathlib import Path

# Get absolute path to project root (fileOrganizerMcp/)
project_root = Path(__file__).parent.parent.resolve()
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# NOW import other modules
import asyncio
import logging

from cognisort import __version__
from cognisort.logger_config import setup_logging
from cognisort.mcp_handlers.server import MCPServerWrapper


def main():
    """Main entry point for CogniSort."""
    # Setup logging (both file + stdout, DEBUG level)
    setup_logging(level="DEBUG")

    logger = logging.getLogger(__name__)
    logger.info(f"CogniSort v{__version__} starting...")

    # Create and run MCP server
    server = MCPServerWrapper()

    try:
        asyncio.run(server.run())
    except KeyboardInterrupt:
        logger.info("CogniSort shutting down...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"CogniSort error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()