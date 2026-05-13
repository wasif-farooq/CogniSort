"""Validators for CogniSort."""

from pathlib import Path
from typing import Any, Dict, List

from cognisort.core.models.exceptions import ValidationError


def validate_folder_path(folder_path: str) -> None:
    """
    Validate a folder path.

    Args:
        folder_path: Path to validate

    Raises:
        ValidationError: If path is invalid
    """
    if not folder_path:
        raise ValidationError("folder_path", folder_path, "Path cannot be empty")

    path = Path(folder_path)

    if not path.exists():
        raise ValidationError("folder_path", folder_path, "Folder does not exist")

    if not path.is_dir():
        raise ValidationError("folder_path", folder_path, "Path is not a directory")

    # Check for protected patterns
    for part in path.parts:
        if part.startswith('.') and part not in ['.']:
            # Allow hidden folders but warn
            pass
        if part in ['__pycache__', 'node_modules', '.git']:
            raise ValidationError(
                "folder_path",
                folder_path,
                f"Path contains protected folder: {part}"
            )


def validate_file_path(file_path: str) -> None:
    """
    Validate a file path.

    Args:
        file_path: Path to validate

    Raises:
        ValidationError: If path is invalid
    """
    if not file_path:
        raise ValidationError("file_path", file_path, "Path cannot be empty")

    path = Path(file_path)

    if not path.exists():
        raise ValidationError("file_path", file_path, "File does not exist")

    if not path.is_file():
        raise ValidationError("file_path", file_path, "Path is not a file")


def validate_plan(plan: List[Dict[str, Any]], allow_empty: bool = False) -> None:
    """
    Validate a file organization plan.

    Args:
        plan: List of plan items (dict with 'file' and 'folder' keys)
        allow_empty: Whether to allow empty plans

    Raises:
        ValidationError: If plan is invalid
    """
    if not allow_empty and not plan:
        raise ValidationError("plan", plan, "Plan cannot be empty")

    for i, item in enumerate(plan):
        if not isinstance(item, dict):
            raise ValidationError(
                "plan",
                str(item),
                f"Item {i} is not a dictionary"
            )

        if "file" not in item:
            raise ValidationError(
                "plan",
                str(item),
                f"Item {i} missing 'file' key"
            )

        if "folder" not in item:
            raise ValidationError(
                "plan",
                str(item),
                f"Item {i} missing 'folder' key"
            )

        file_name = item["file"]
        folder_name = item["folder"]

        if not file_name or not isinstance(file_name, str):
            raise ValidationError(
                "plan",
                str(item),
                f"Item {i}: 'file' must be a non-empty string"
            )

        if not folder_name or not isinstance(folder_name, str):
            raise ValidationError(
                "plan",
                str(item),
                f"Item {i}: 'folder' must be a non-empty string"
            )

        # Validate folder name doesn't contain path separators
        if '/' in folder_name or '\\' in folder_name:
            raise ValidationError(
                "plan",
                str(item),
                f"Item {i}: 'folder' cannot contain path separators"
            )


def validate_max_files(max_files: int) -> None:
    """
    Validate max_files parameter.

    Args:
        max_files: Maximum number of files

    Raises:
        ValidationError: If value is invalid
    """
    if not isinstance(max_files, int):
        raise ValidationError("max_files", max_files, "Must be an integer")

    if max_files < 1:
        raise ValidationError("max_files", max_files, "Must be at least 1")

    if max_files > 10000:
        raise ValidationError("max_files", max_files, "Maximum is 10000")


def validate_extension(extension: str) -> None:
    """
    Validate a file extension.

    Args:
        extension: File extension (e.g., '.txt', '.pdf')

    Raises:
        ValidationError: If extension is invalid
    """
    if not extension:
        raise ValidationError("extension", extension, "Extension cannot be empty")

    if not extension.startswith('.'):
        raise ValidationError(
            "extension",
            extension,
            "Extension must start with '.'"
        )

    if len(extension) > 20:
        raise ValidationError(
            "extension",
            extension,
            "Extension is too long"
        )