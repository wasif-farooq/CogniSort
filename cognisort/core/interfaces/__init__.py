"""Core interfaces for CogniSort."""

from .file_analyzer import IFileAnalyzer
from .file_organizer import IFileOrganizer
from .undo_manager import IUndoManager
from .file_repository import IFileRepository

__all__ = [
    "IFileAnalyzer",
    "IFileOrganizer",
    "IUndoManager",
    "IFileRepository",
]