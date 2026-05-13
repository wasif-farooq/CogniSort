"""Move plan and result models."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MovePlan:
    """
    Represents a single file move operation.

    Attributes:
        file_name: Name of the file to move (not full path)
        destination_folder: Name of the destination folder
    """
    file_name: str
    destination_folder: str

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "file": self.file_name,
            "folder": self.destination_folder,
        }


@dataclass
class MoveRecord:
    """
    Represents the result of a single move operation.

    Attributes:
        from_path: Original file path
        to_path: Destination file path
        success: Whether the operation succeeded
        error: Error message if failed
    """
    from_path: str
    to_path: str
    success: bool
    error: Optional[str] = None


@dataclass
class OrganizationResult:
    """
    Represents the result of a batch organization operation.

    Attributes:
        success: Whether all operations succeeded
        total_planned: Total number of planned moves
        moved_count: Number of successfully moved files
        error_count: Number of failed operations
        moved: List of successful move records
        errors: List of failed operations with error details
        skipped_duplicates: Files that were renamed due to conflicts
        created_folders: List of newly created folders
    """
    success: bool
    total_planned: int
    moved_count: int
    error_count: int
    moved: list[MoveRecord] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    skipped_duplicates: list[dict] = field(default_factory=list)
    created_folders: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "success": self.success,
            "total_planned": self.total_planned,
            "moved_count": self.moved_count,
            "error_count": self.error_count,
            "moved": [
                {"from": m.from_path, "to": m.to_path}
                for m in self.moved
            ],
            "errors": self.errors,
            "skipped_duplicates": self.skipped_duplicates,
            "created_folders": self.created_folders,
        }


@dataclass
class UndoResult:
    """
    Represents the result of an undo operation.

    Attributes:
        success: Whether the undo succeeded
        undone_count: Number of operations undone
        undone_files: List of files that were restored
        errors: List of errors that occurred during undo
    """
    success: bool
    undone_count: int
    undone_files: list[str] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)


@dataclass
class FolderAnalysis:
    """
    Represents the analysis of a folder's contents.

    Attributes:
        folder: Path to the analyzed folder
        total_files: Number of files found
        skipped_count: Number of files skipped
        files: List of FileInfo objects
        skipped: List of skipped files with reasons
    """
    folder: str
    total_files: int
    skipped_count: int
    files: list = field(default_factory=list)
    skipped: list = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "folder": self.folder,
            "total_files": self.total_files,
            "skipped_count": self.skipped_count,
            "files": [f.to_dict() if hasattr(f, 'to_dict') else f for f in self.files],
            "skipped": self.skipped,
        }