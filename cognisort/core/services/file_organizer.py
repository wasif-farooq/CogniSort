"""File organizer implementation."""

import logging
from pathlib import Path

from cognisort.config.settings import Settings
from cognisort.core.interfaces.file_analyzer import IFileAnalyzer
from cognisort.core.interfaces.file_organizer import IFileOrganizer
from cognisort.core.models.move_plan import (
    MovePlan,
    OrganizationResult,
    MoveRecord,
    FolderAnalysis,
)
from cognisort.core.models.exceptions import (
    FileNotFoundError,
    OperationError,
    ValidationError,
)
from cognisort.core.services.file_analyzer import FileAnalyzer
from cognisort.core.services.file_repository import FileRepository
from cognisort.core.services.undo_manager import UndoManager


class FileOrganizer(IFileOrganizer):
    """
    Handles file organization operations.

    Coordinates file analysis, planning, and execution with undo support.
    """

    def __init__(self, analyzer: IFileAnalyzer = None):
        """
        Initialize the file organizer.

        Args:
            analyzer: Optional file analyzer. If not provided, creates default.
        """
        self._settings = Settings.get_instance()
        self._logger = logging.getLogger(__name__)

        # Initialize components
        self._analyzer = analyzer or FileAnalyzer(self._settings)
        self._repository = FileRepository()
        self._undo_manager = UndoManager()

        self._logger.info("FileOrganizer initialized")

    @property
    def analyzer(self) -> IFileAnalyzer:
        """Get the file analyzer instance."""
        return self._analyzer

    def analyze_folder(self, folder_path: str, max_files: int = 100) -> FolderAnalysis:
        """
        Analyze all files in a folder.

        Args:
            folder_path: Path to the folder
            max_files: Maximum number of files to analyze

        Returns:
            FolderAnalysis containing list of FileInfo objects
        """
        self._logger.info(f"Analyzing folder: {folder_path}")
        return self._analyzer.analyze_folder(folder_path, max_files)

    def analyze_file(self, file_path: str):
        """
        Analyze a single file.

        Args:
            file_path: Full path to the file

        Returns:
            FileInfo object
        """
        self._logger.debug(f"Analyzing file: {file_path}")
        return self._analyzer.analyze(file_path)

    def execute_plan(self, folder_path: str, plan: list[MovePlan]) -> OrganizationResult:
        """
        Execute a file organization plan.

        Args:
            folder_path: Path to the folder containing files
            plan: List of MovePlan objects

        Returns:
            OrganizationResult containing operation results
        """
        self._logger.info(f"Executing organization plan: {len(plan)} files")

        target_path = Path(folder_path).resolve()

        # Validate folder
        if not target_path.exists():
            raise FileNotFoundError(folder_path)

        if not target_path.is_dir():
            raise ValidationError("folder_path", folder_path, "Not a directory")

        if not plan:
            self._logger.warning("Empty plan provided")
            return OrganizationResult(
                success=True,
                total_planned=0,
                moved_count=0,
                error_count=0,
            )

        moved = []
        errors = []
        skipped_duplicates = []
        created_folders = set()

        # Process each move
        for move_plan in plan:
            file_name = move_plan.file_name
            folder_name = move_plan.destination_folder

            source = target_path / file_name
            dest_folder = target_path / folder_name
            dest = dest_folder / file_name

            # Validate source exists
            if not source.exists():
                error_msg = f"File not found: {file_name}"
                self._logger.warning(error_msg)
                errors.append({"file": file_name, "error": error_msg})
                continue

            # Create destination folder if needed
            if folder_name not in created_folders:
                try:
                    dest_folder.mkdir(parents=True, exist_ok=True)
                    created_folders.add(folder_name)
                    self._logger.debug(f"Created folder: {folder_name}")
                except Exception as e:
                    error_msg = f"Failed to create folder {folder_name}: {e}"
                    self._logger.error(error_msg)
                    errors.append({"file": file_name, "error": error_msg})
                    continue

            # Handle duplicate filenames
            if dest.exists():
                stem = Path(file_name).stem
                ext = Path(file_name).suffix
                counter = 1

                while dest.exists():
                    dest = dest_folder / f"{stem}_{counter}{ext}"
                    counter += 1

                original_name = file_name
                file_name = dest.name
                skipped_duplicates.append({
                    "original": original_name,
                    "renamed_to": file_name,
                })
                self._logger.info(f"Duplicate renamed: {original_name} -> {file_name}")

            # Perform the move
            try:
                source.rename(dest)
                moved_record = MoveRecord(
                    from_path=str(source),
                    to_path=str(dest),
                    success=True,
                )
                moved.append(moved_record)

                # Record for undo
                self._undo_manager.record_operation(str(source), str(dest))

                self._logger.debug(f"Moved: {file_name} -> {folder_name}/")

            except Exception as e:
                error_msg = str(e)
                self._logger.error(f"Failed to move {file_name}: {error_msg}")
                errors.append({"file": file_name, "error": error_msg})
                moved.append(MoveRecord(
                    from_path=str(source),
                    to_path="",
                    success=False,
                    error=error_msg,
                ))

        # Build result
        success = len(errors) == 0
        total = len(plan)
        moved_count = len([m for m in moved if m.success])
        error_count = len([m for m in moved if not m.success])

        self._logger.info(
            f"Organization complete: {moved_count}/{total} moved, "
            f"{error_count} errors, {len(skipped_duplicates)} renamed"
        )

        return OrganizationResult(
            success=success,
            total_planned=total,
            moved_count=moved_count,
            error_count=error_count,
            moved=moved,
            errors=errors,
            skipped_duplicates=skipped_duplicates,
            created_folders=list(created_folders),
        )

    def can_undo(self) -> bool:
        """Check if undo is possible."""
        return self._undo_manager.has_history()

    def undo_last(self) -> bool:
        """
        Undo the last organization operation.

        Returns:
            True if undo was successful, False otherwise
        """
        self._logger.info("Attempting to undo last operation")
        result = self._undo_manager.undo_last()
        return result.success

    def undo_all(self) -> dict:
        """
        Undo all organization operations.

        Returns:
            Dictionary with undo results
        """
        self._logger.info("Attempting to undo all operations")
        result = self._undo_manager.undo_all()
        return result.to_dict()

    def get_undo_count(self) -> int:
        """Get number of operations that can be undone."""
        return self._undo_manager.get_history_count()