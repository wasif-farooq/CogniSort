"""Logging setup for CogniSort."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from logging import Logger


def setup_logging(level: str = "DEBUG", log_file: Optional[str] = None) -> None:
    """
    Configure logging for CogniSort.

    Sets up logging with both file and console handlers.
    Log file is stored at ~/.cognisort/logs/app.log by default.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional custom log file path. If None, uses default.
    """
    # Create log directory if needed
    log_dir = Path.home() / ".cognisort" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    # Determine log file path
    if log_file is None:
        log_file_path = log_dir / "app.log"
    else:
        log_file_path = Path(log_file)

    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    simple_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper(), logging.DEBUG))

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # File handler - captures all logs
    try:
        file_handler = logging.FileHandler(log_file_path, mode='a', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)  # Capture everything in file
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)
    except Exception as e:
        print(f"Warning: Could not create log file: {e}", file=sys.stderr)

    # Console handler - captures info and above
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
    console_handler.setFormatter(simple_formatter)
    root_logger.addHandler(console_handler)

    # Set specific loggers to appropriate levels
    # Keep cognisort loggers at DEBUG for detailed tracking
    logging.getLogger("cognisort").setLevel(logging.DEBUG)

    # Reduce noise from third-party libraries
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)

    # Log startup info
    root_logger.info(f"Logging initialized: level={level}, file={log_file_path}")