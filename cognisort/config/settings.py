"""Configuration settings for CogniSort."""

import os
import logging
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "DEBUG"
    log_file: Optional[str] = None

    @property
    def log_dir(self) -> Path:
        """Get default log directory."""
        return Path.home() / ".cognisort" / "logs"

    @property
    def default_log_file(self) -> Path:
        """Get default log file path."""
        return self.log_dir / "app.log"


@dataclass
class FileAnalyzerConfig:
    """File analyzer configuration."""
    max_preview_length: int = 2000
    max_file_size_mb: float = 100.0


@dataclass
class FileOrganizerConfig:
    """File organizer configuration."""
    max_files_default: int = 100
    skip_patterns: list = field(default_factory=lambda: ['.DS_Store', 'Thumbs.db', 'desktop.ini'])
    protected_folders: list = field(default_factory=lambda: ['.git', '.svn', '.hg', '__pycache__', 'node_modules'])


class Settings:
    """
    Singleton configuration class for CogniSort.

    Loads settings from environment variables with sensible defaults.
    Environment variables take precedence over defaults.
    """

    _instance: Optional["Settings"] = None

    def __init__(self):
        # Logging config
        self._logging = LoggingConfig(
            level=os.getenv("COGNISORT_LOG_LEVEL", "DEBUG"),
            log_file=os.getenv("COGNISORT_LOG_FILE")
        )

        # File analyzer config
        self._analyzer = FileAnalyzerConfig(
            max_preview_length=int(os.getenv("COGNISORT_MAX_PREVIEW_LENGTH", "2000"))
        )

        # File organizer config
        self._organizer = FileOrganizerConfig(
            max_files_default=int(os.getenv("COGNISORT_MAX_FILES", "100"))
        )

    @classmethod
    def get_instance(cls) -> "Settings":
        """Get singleton instance of Settings."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def from_env(cls) -> "Settings":
        """Create fresh instance from environment (for testing)."""
        instance = cls()
        return instance

    @property
    def logging(self) -> LoggingConfig:
        """Get logging configuration."""
        return self._logging

    @property
    def analyzer(self) -> FileAnalyzerConfig:
        """Get file analyzer configuration."""
        return self._analyzer

    @property
    def organizer(self) -> FileOrganizerConfig:
        """Get file organizer configuration."""
        return self._organizer

    @property
    def binary_extensions(self) -> set:
        """Get set of binary file extensions."""
        return {
            '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.ico', '.webp',
            '.mp3', '.wav', '.ogg', '.flac', '.mp4', '.avi', '.mov', '.mkv',
            '.zip', '.tar', '.gz', '.rar', '.7z',
            '.exe', '.dll', '.so', '.dylib',
            '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'
        }

    @property
    def text_extensions(self) -> set:
        """Get set of text file extensions."""
        return {
            '.txt', '.md', '.py', '.js', '.ts', '.java', '.c', '.cpp',
            '.h', '.rs', '.go', '.html', '.css', '.json', '.xml', '.csv',
            '.yaml', '.yml', '.sql', '.sh', '.bash', '.zsh', '.ini', '.cfg',
            '.log', '.rst', '.tex', '.r', '.scala', '.kt', '.swift'
        }

    def __repr__(self) -> str:
        return (
            f"Settings(log_level={self._logging.level}, "
            f"max_preview={self._analyzer.max_preview_length}, "
            f"max_files={self._organizer.max_files_default})"
        )