"""Custom exceptions for CogniSort."""


class CogniSortError(Exception):
    """Base exception for all CogniSort errors."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def __repr__(self) -> str:
        if self.details:
            return f"{self.__class__.__name__}({self.message!r}, details={self.details})"
        return f"{self.__class__.__name__}({self.message!r})"


class FileNotFoundError(CogniSortError):
    """Raised when a file is not found."""

    def __init__(self, file_path: str):
        super().__init__(
            f"File not found: {file_path}",
            details={"file_path": file_path}
        )
        self.file_path = file_path


class OperationError(CogniSortError):
    """Raised when a file operation fails."""

    def __init__(self, operation: str, file_path: str, reason: str):
        super().__init__(
            f"Operation '{operation}' failed for {file_path}: {reason}",
            details={
                "operation": operation,
                "file_path": file_path,
                "reason": reason,
            }
        )
        self.operation = operation
        self.file_path = file_path
        self.reason = reason


class ValidationError(CogniSortError):
    """Raised when input validation fails."""

    def __init__(self, field: str, value, reason: str):
        super().__init__(
            f"Validation failed for '{field}': {reason}",
            details={
                "field": field,
                "value": str(value),
                "reason": reason,
            }
        )
        self.field = field
        self.value = value
        self.reason = reason


class ConfigurationError(CogniSortError):
    """Raised when configuration is invalid."""

    def __init__(self, setting: str, reason: str):
        super().__init__(
            f"Invalid configuration for '{setting}': {reason}",
            details={"setting": setting, "reason": reason}
        )
        self.setting = setting
        self.reason = reason