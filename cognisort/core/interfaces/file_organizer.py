"""File organizer interface."""

from typing import Protocol
from cognisort.core.models.move_plan import MovePlan, OrganizationResult


class IFileOrganizer(Protocol):
    """
    Protocol for file organization implementations.

    Implement this interface to provide custom file organization behavior.
    """

    def execute_plan(self, folder_path: str, plan: list[MovePlan]) -> OrganizationResult:
        """
        Execute a file organization plan.

        Args:
            folder_path: Path to the folder containing files
            plan: List of MovePlan objects specifying file-to-folder mappings

        Returns:
            OrganizationResult containing operation results
        """
        ...

    def can_undo(self) -> bool:
        """
        Check if there are operations that can be undone.

        Returns:
            True if undo is possible, False otherwise
        """
        ...