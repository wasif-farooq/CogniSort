"""File information model."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class FileCategory(Enum):
    """Categories for file type classification."""
    TEXT = "text"
    BINARY = "binary"
    DOCUMENT = "document"
    UNKNOWN = "unknown"


@dataclass
class FileInfo:
    """
    Represents metadata about a file.

    Attributes:
        name: File name (not full path)
        path: Full path to the file
        extension: File extension (e.g., ".txt", ".pdf")
        size_mb: File size in megabytes
        mime_type: MIME type of the file
        modified: Last modified timestamp
        preview: Content preview (text) or type indicator (binary)
        file_hash: SHA256 hash of file content
        category: File category (text, binary, document, unknown)
    """
    name: str
    path: str
    extension: str
    size_mb: float
    mime_type: str
    modified: str
    preview: str
    file_hash: str
    category: FileCategory = FileCategory.UNKNOWN

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "name": self.name,
            "path": self.path,
            "extension": self.extension,
            "size_mb": self.size_mb,
            "mime_type": self.mime_type,
            "modified": self.modified,
            "preview": self.preview,
            "file_hash": self.file_hash,
            "category": self.category.value,
        }

    def __repr__(self) -> str:
        return (
            f"FileInfo(name={self.name!r}, extension={self.extension!r}, "
            f"size_mb={self.size_mb}, category={self.category.value})"
        )