"""File repository interface."""

from pathlib import Path
from typing import Protocol


class IFileRepository(Protocol):
    """
    Protocol for file operation implementations.

    Implement this interface to provide custom file operation behavior.
    """

    def move(self, source: Path, destination: Path) -> bool:
        """
        Move a file from source to destination.

        Args:
            source: Source file path
            destination: Destination file path

        Returns:
            True if successful, False otherwise
        """
        ...

    def exists(self, path: Path) -> bool:
        """
        Check if a path exists.

        Args:
            path: Path to check

        Returns:
            True if path exists, False otherwise
        """
        ...

    def is_file(self, path: Path) -> bool:
        """
        Check if path is a file.

        Args:
            path: Path to check

        Returns:
            True if path is a file, False otherwise
        """
        ...

    def is_directory(self, path: Path) -> bool:
        """
        Check if path is a directory.

        Args:
            path: Path to check

        Returns:
            True if path is a directory, False otherwise
        """
        ...

    def create_directory(self, path: Path) -> bool:
        """
        Create a directory.

        Args:
            path: Directory path to create

        Returns:
            True if created successfully, False otherwise
        """
        ...