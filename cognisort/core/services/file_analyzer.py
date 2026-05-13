"""File analyzer implementation."""

import hashlib
import logging
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    import magic
except ImportError:
    magic = None

from cognisort.config.settings import Settings
from cognisort.core.interfaces.file_analyzer import IFileAnalyzer
from cognisort.core.models.file_info import FileInfo, FileCategory
from cognisort.core.models.move_plan import FolderAnalysis
from cognisort.core.models.exceptions import FileNotFoundError, ValidationError


class FileAnalyzer(IFileAnalyzer):
    """
    Analyzes files to extract metadata and content previews.

    Handles both text and binary files, providing appropriate previews
    based on file type.
    """

    def __init__(self, settings: Optional[Settings] = None):
        """
        Initialize the file analyzer.

        Args:
            settings: Optional Settings instance. If not provided, uses singleton.
        """
        self._settings = settings or Settings.get_instance()
        self._logger = logging.getLogger(__name__)

        # Initialize MIME type detection
        if magic is None:
            self._mime = mimetypes.MimeTypes()
        else:
            self._mime = magic.Magic(mime=True)

    def analyze(self, file_path: str) -> FileInfo:
        """
        Analyze a single file and return its metadata.

        Args:
            file_path: Full path to the file

        Returns:
            FileInfo object containing file metadata

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        self._logger.debug(f"Analyzing file: {file_path}")

        path = Path(file_path)

        if not path.exists():
            self._logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(file_path)

        if not path.is_file():
            raise ValidationError("file_path", file_path, "Path is not a file")

        # Get file stats
        stats = path.stat()
        ext = path.suffix.lower()
        size_mb = stats.st_size / (1024 * 1024)
        modified = datetime.fromtimestamp(stats.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

        # Get MIME type
        mime_type = self._get_mime_type(file_path)

        # Generate preview based on file type
        preview = self._generate_preview(file_path, ext)

        # Compute file hash
        file_hash = self._compute_hash(file_path)

        # Determine category
        category = self.categorize(ext)

        self._logger.debug(
            f"Analyzed: {path.name}, ext={ext}, size={size_mb:.2f}MB, category={category.value}"
        )

        return FileInfo(
            name=path.name,
            path=str(path.resolve()),
            extension=ext,
            size_mb=round(size_mb, 2),
            mime_type=mime_type,
            modified=modified,
            preview=preview,
            file_hash=file_hash,
            category=category,
        )

    def analyze_folder(self, folder_path: str, max_files: int = 100) -> FolderAnalysis:
        """
        Analyze all files in a folder.

        Args:
            folder_path: Path to the folder
            max_files: Maximum number of files to analyze

        Returns:
            FolderAnalysis containing list of FileInfo objects
        """
        self._logger.info(f"Scanning folder: {folder_path}")

        path = Path(folder_path)

        if not path.exists():
            raise FileNotFoundError(folder_path)

        if not path.is_dir():
            raise ValidationError("folder_path", folder_path, "Path is not a directory")

        files = []
        skipped = []

        skip_patterns = self._settings.organizer.skip_patterns
        protected_folders = self._settings.organizer.protected_folders

        for item in path.iterdir():
            if not item.is_file():
                continue

            # Skip hidden and system files
            if item.name in skip_patterns or item.name.startswith('.'):
                skipped.append({
                    "name": item.name,
                    "reason": "hidden or system file"
                })
                self._logger.debug(f"Skipped (system): {item.name}")
                continue

            # Skip protected folders in path (if any files leak through)
            if item.name in protected_folders:
                skipped.append({
                    "name": item.name,
                    "reason": "protected folder"
                })
                continue

            try:
                file_info = self.analyze(str(item))
                files.append(file_info)

                if len(files) >= max_files:
                    self._logger.info(f"Reached max_files limit: {max_files}")
                    break

            except Exception as e:
                skipped.append({
                    "name": item.name,
                    "reason": f"error: {str(e)}"
                })
                self._logger.warning(f"Failed to analyze {item.name}: {e}")

        self._logger.info(
            f"Folder scan complete: {len(files)} files analyzed, {len(skipped)} skipped"
        )

        return FolderAnalysis(
            folder=str(path.resolve()),
            total_files=len(files),
            skipped_count=len(skipped),
            files=files,
            skipped=skipped,
        )

    def categorize(self, extension: str) -> FileCategory:
        """
        Categorize a file based on its extension.

        Args:
            extension: File extension (e.g., '.txt', '.pdf')

        Returns:
            FileCategory enum value
        """
        ext = extension.lower()

        if ext in self._settings.text_extensions:
            return FileCategory.TEXT
        elif ext in self._settings.binary_extensions:
            return FileCategory.BINARY
        elif ext in ['.pdf', '.doc', '.docx']:
            return FileCategory.DOCUMENT
        else:
            return FileCategory.UNKNOWN

    def _get_mime_type(self, file_path: str) -> str:
        """Detect MIME type of a file."""
        try:
            if magic:
                return self._mime.from_file(file_path) or 'unknown'
            else:
                mime = mimetypes.guess_type(file_path)[0]
                return mime or 'unknown'
        except Exception:
            return 'unknown'

    def _generate_preview(self, file_path: str, extension: str) -> str:
        """Generate appropriate preview based on file type."""
        max_length = self._settings.analyzer.max_preview_length

        # Binary files get a type indicator
        if extension in self._settings.binary_extensions:
            return self._generate_binary_preview(file_path, extension)

        # Text files get content preview
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(max_length)
                return content.strip() if content else "[Empty file]"
        except Exception as e:
            return f"[Cannot read: {str(e)}]"

    def _generate_binary_preview(self, file_path: str, extension: str) -> str:
        """Generate preview information for binary files."""
        try:
            stats = Path(file_path).stat()
            size_kb = stats.st_size / 1024
            size_str = f"{size_kb:.1f}KB" if size_kb < 1024 else f"{size_kb/1024:.1f}MB"

            # Try to get image dimensions
            if extension in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp']:
                dims = self._get_image_dimensions(file_path)
                if dims:
                    return f"[Binary {extension.replace('.', '').upper()} image - {dims} - {size_str}]"

            return f"[Binary {extension.replace('.', '').upper()} file - {size_str}]"

        except Exception:
            return f"[Binary file - {extension}]"

    def _get_image_dimensions(self, file_path: str) -> Optional[str]:
        """Try to extract image dimensions."""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(32)

            # PNG
            if header.startswith(b'\x89PNG\r\n\x1a\n'):
                w = int.from_bytes(header[16:20], 'big')
                h = int.from_bytes(header[20:24], 'big')
                return f"{w}x{h}"

            # JPEG
            if header[:2] == b'\xff\xd8':
                return "[JPEG]"

            # BMP
            if header[:2] == b'BM':
                w = int.from_bytes(header[18:22], 'little')
                h = int.from_bytes(header[22:26], 'little')
                return f"{w}x{h}"

            return None
        except Exception:
            return None

    def _compute_hash(self, file_path: str) -> str:
        """Compute SHA256 hash of file."""
        hasher = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception:
            return hashlib.sha256(file_path.encode()).hexdigest()