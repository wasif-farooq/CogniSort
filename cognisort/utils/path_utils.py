"""Path utilities for CogniSort."""

import os
from pathlib import Path
from typing import Optional


PROTECTED_PATTERNS = [
    '.git',
    '.svn',
    '.hg',
    '__pycache__',
    'node_modules',
    '.venv',
    'venv',
]


def resolve_path(path: str, must_exist: bool = True) -> Path:
    """
    Resolve a path to an absolute Path object.

    Args:
        path: Path string (can include ~ for home directory)
        must_exist: If True, raises error if path doesn't exist

    Returns:
        Resolved absolute Path object

    Raises:
        FileNotFoundError: If must_exist=True and path doesn't exist
    """
    # Expand user home directory
    resolved = Path(path).expanduser().resolve()

    if must_exist and not resolved.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")

    return resolved


def safe_path(path: str, base_dir: Optional[str] = None) -> Path:
    """
    Resolve a path safely, optionally ensuring it's within a base directory.

    Args:
        path: Path string to resolve
        base_dir: Optional base directory to restrict path to

    Returns:
        Resolved Path object

    Raises:
        ValueError: If path would escape base directory
    """
    resolved = resolve_path(path, must_exist=False)

    if base_dir:
        base_resolved = resolve_path(base_dir, must_exist=True)

        # Check if resolved path is within base directory
        try:
            resolved.relative_to(base_resolved)
        except ValueError:
            raise ValueError(
                f"Path '{path}' would escape base directory '{base_dir}'"
            )

    return resolved


def is_safe_path(path: str, base_dir: Optional[str] = None) -> bool:
    """
    Check if a path is safe (exists and doesn't escape base).

    Args:
        path: Path string to check
        base_dir: Optional base directory to check against

    Returns:
        True if path is safe, False otherwise
    """
    try:
        resolved = safe_path(path, base_dir)
        return True
    except (ValueError, FileNotFoundError):
        return False


def is_protected(path: Path) -> bool:
    """
    Check if a path points to a protected location.

    Args:
        path: Path to check

    Returns:
        True if path is protected, False otherwise
    """
    parts = path.parts

    for part in parts:
        if part in PROTECTED_PATTERNS:
            return True

    return False


def normalize_path(path: str) -> str:
    """
    Normalize a path string to a consistent format.

    Args:
        path: Path string to normalize

    Returns:
        Normalized path string
    """
    return str(Path(path).expanduser().resolve())


def get_relative_path(path: str, base: str) -> str:
    """
    Get relative path from base to path.

    Args:
        path: Target path
        base: Base path

    Returns:
        Relative path string
    """
    path_obj = Path(path).resolve()
    base_obj = Path(base).resolve()

    try:
        return str(path_obj.relative_to(base_obj))
    except ValueError:
        # Paths are not relative, return absolute
        return str(path_obj)


def ensure_directory(path: str) -> Path:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path

    Returns:
        Path object for the directory
    """
    dir_path = Path(path).expanduser().resolve()
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path