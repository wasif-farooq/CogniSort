"""File repository implementation."""

import logging
from pathlib import Path
from typing import Optional

from cognisort.core.interfaces.file_repository import IFileRepository
from cognisort.core.models.exceptions import OperationError


class FileRepository(IFileRepository):
    """
    Default implementation of file operations.

    Provides basic file system operations with error handling.
    """

    def __init__(self):
        self._logger = logging.getLogger(__name__)

    def move(self, source: Path, destination: Path) -> bool:
        """
        Move a file from source to destination.

        Args:
            source: Source file path
            destination: Destination file path

        Returns:
            True if successful

        Raises:
            OperationError: If the move operation fails
        """
        self._logger.debug(f"Moving: {source} -> {destination}")

        try:
            if not source.exists():
                raise OperationError("move", str(source), "Source file does not exist")

            if source.is_dir():
                raise OperationError("move", str(source), "Source is a directory")

            if destination.exists():
                raise OperationError("move", str(destination), "Destination already exists")

            destination.parent.mkdir(parents=True, exist_ok=True)
            source.rename(destination)

            self._logger.debug(f"Successfully moved: {source.name}")
            return True

        except OperationError:
            raise
        except Exception as e:
            raise OperationError("move", str(source), str(e))

    def exists(self, path: Path) -> bool:
        """Check if a path exists."""
        return path.exists()

    def is_file(self, path: Path) -> bool:
        """Check if path is a file."""
        return path.is_file() if path.exists() else False

    def is_directory(self, path: Path) -> bool:
        """Check if path is a directory."""
        return path.is_dir() if path.exists() else False

    def create_directory(self, path: Path) -> bool:
        """Create a directory if it doesn't exist."""
        try:
            path.mkdir(parents=True, exist_ok=True)
            self._logger.debug(f"Created directory: {path}")
            return True
        except Exception as e:
            self._logger.error(f"Failed to create directory {path}: {e}")
            return False

    def read_text(self, path: Path, encoding: str = "utf-8", errors: str = "ignore") -> Optional[str]:
        """Read text content from a file."""
        try:
            return path.read_text(encoding=encoding, errors=errors)
        except Exception as e:
            self._logger.debug(f"Failed to read {path}: {e}")
            return None

    def get_stat(self, path: Path) -> Optional:
        """Get file stats."""
        try:
            return path.stat() if path.exists() else None
        except Exception:
            return None