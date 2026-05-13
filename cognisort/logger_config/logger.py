"""Logger factory for CogniSort."""

import logging


def get_logger(name: str) -> "logging.Logger":
    """
    Get a logger for a specific module.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Logger instance
    """
    return logging.getLogger(name)