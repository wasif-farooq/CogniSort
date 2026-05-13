"""File analyzer interface."""

from typing import Protocol
from cognisort.core.models.file_info import FileInfo
from cognisort.core.models.move_plan import FolderAnalysis


class IFileAnalyzer(Protocol):
    """
    Protocol for file analysis implementations.

    Implement this interface to provide custom file analysis behavior.
    """

    def analyze(self, file_path: str) -> FileInfo:
        """
        Analyze a single file and return its metadata.

        Args:
            file_path: Full path to the file

        Returns:
            FileInfo object containing file metadata

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        ...

    def analyze_folder(self, folder_path: str, max_files: int = 100) -> FolderAnalysis:
        """
        Analyze all files in a folder.

        Args:
            folder_path: Path to the folder
            max_files: Maximum number of files to analyze

        Returns:
            FolderAnalysis containing list of FileInfo objects
        """
        ...

    def categorize(self, extension: str) -> str:
        """
        Categorize a file based on its extension.

        Args:
            extension: File extension (e.g., '.txt', '.pdf')

        Returns:
            Category string: 'text', 'binary', 'document', or 'unknown'
        """
        ...