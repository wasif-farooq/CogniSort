"""Undo manager interface."""

from typing import Protocol
from cognisort.core.models.move_plan import UndoResult


class IUndoManager(Protocol):
    """
    Protocol for undo management implementations.

    Implement this interface to provide custom undo behavior.
    """

    def record_operation(self, from_path: str, to_path: str) -> None:
        """
        Record a file operation for potential undo.

        Args:
            from_path: Original file path
            to_path: Destination file path
        """
        ...

    def undo_last(self) -> UndoResult:
        """
        Undo the most recent file operation.

        Returns:
            UndoResult containing operation result
        """
        ...

    def undo_all(self) -> UndoResult:
        """
        Undo all recorded operations.

        Returns:
            UndoResult containing operation results for all undo operations
        """
        ...

    def has_history(self) -> bool:
        """
        Check if there are operations in the history.

        Returns:
            True if history is not empty, False otherwise
        """
        ...

    def clear_history(self) -> None:
        """Clear the operation history."""
        ...