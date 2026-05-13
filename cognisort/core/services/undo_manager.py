"""Undo manager implementation."""

import logging
from dataclasses import dataclass
from pathlib import Path

from cognisort.core.interfaces.undo_manager import IUndoManager
from cognisort.core.models.move_plan import UndoResult
from cognisort.core.models.exceptions import OperationError


@dataclass
class Operation:
    """Represents a reversible file operation."""
    from_path: str
    to_path: str


class UndoManager(IUndoManager):
    """
    Manages undo operations for file organization.

    Uses command pattern to record and reverse file operations.
    """

    def __init__(self):
        """Initialize the undo manager."""
        self._logger = logging.getLogger(__name__)
        self._history: list[Operation] = []

    def record_operation(self, from_path: str, to_path: str) -> None:
        """
        Record a file operation for potential undo.

        Args:
            from_path: Original file path
            to_path: Destination file path
        """
        operation = Operation(from_path=from_path, to_path=to_path)
        self._history.append(operation)
        self._logger.debug(f"Recorded operation: {from_path} -> {to_path}")

    def undo_last(self) -> UndoResult:
        """
        Undo the most recent file operation.

        Returns:
            UndoResult containing operation result

        Raises:
            OperationError: If no operations to undo or undo fails
        """
        if not self._history:
            self._logger.warning("No operations to undo")
            return UndoResult(
                success=False,
                undone_count=0,
                errors=[{"error": "No operations to undo"}]
            )

        operation = self._history.pop()
        self._logger.info(f"Undoing: {operation.to_path} -> {operation.from_path}")

        current_path = Path(operation.to_path)
        original_path = Path(operation.from_path)

        if not current_path.exists():
            self._logger.error(f"Cannot undo: destination file no longer exists")
            return UndoResult(
                success=False,
                undone_count=0,
                errors=[{"error": "File no longer exists at destination"}]
            )

        try:
            current_path.rename(original_path)
            self._logger.info(f"Successfully undone: {original_path.name}")

            return UndoResult(
                success=True,
                undone_count=1,
                undone_files=[operation.to_path]
            )

        except Exception as e:
            self._logger.error(f"Failed to undo: {e}")
            return UndoResult(
                success=False,
                undone_count=0,
                errors=[{"error": str(e), "from": operation.to_path}]
            )

    def undo_all(self) -> UndoResult:
        """
        Undo all recorded operations in reverse order.

        Returns:
            UndoResult containing results for all undo operations
        """
        if not self._history:
            self._logger.warning("No operations to undo")
            return UndoResult(
                success=True,
                undone_count=0
            )

        self._logger.info(f"Undoing all {len(self._history)} operations")

        undone_files = []
        errors = []

        # Undo in reverse order (last to first)
        while self._history:
            operation = self._history.pop()
            current_path = Path(operation.to_path)
            original_path = Path(operation.from_path)

            if not current_path.exists():
                error_msg = f"Cannot undo: {operation.to_path} no longer exists"
                self._logger.warning(error_msg)
                errors.append({"error": error_msg, "from": operation.to_path})
                continue

            try:
                current_path.rename(original_path)
                undone_files.append(operation.to_path)
                self._logger.debug(f"Undone: {operation.to_path}")

            except Exception as e:
                error_msg = f"Failed to undo {operation.to_path}: {e}"
                self._logger.error(error_msg)
                errors.append({"error": str(e), "from": operation.to_path})

        success = len(errors) == 0
        self._logger.info(f"Undo all complete: {len(undone_files)} undone, {len(errors)} errors")

        return UndoResult(
            success=success,
            undone_count=len(undone_files),
            undone_files=undone_files,
            errors=errors
        )

    def has_history(self) -> bool:
        """Check if there are operations in the history."""
        return len(self._history) > 0

    def clear_history(self) -> None:
        """Clear the operation history."""
        count = len(self._history)
        self._history.clear()
        self._logger.info(f"Cleared {count} operations from history")

    def get_history_count(self) -> int:
        """Get the number of operations in history."""
        return len(self._history)