"""Logging decorators for CogniSort."""

import functools
import logging
from typing import Callable, Any


def log_operation(operation_name: str = None):
    """
    Decorator to automatically log function operations.

    Logs the start, successful completion, and any errors.

    Args:
        operation_name: Name of the operation. If None, uses function name.

    Example:
        @log_operation("analyze folder")
        def analyze_folder(self, path):
            ...
    """
    def decorator(func: Callable) -> Callable:
        op_name = operation_name or func.__name__

        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(func.__module__)

            logger.info(f"Starting: {op_name}")

            try:
                result = func(*args, **kwargs)
                logger.info(f"Completed: {op_name}")
                return result

            except Exception as e:
                logger.error(f"Failed: {op_name} - {e}")
                raise

        return wrapper

    return decorator


def log_async_operation(operation_name: str = None):
    """
    Decorator to automatically log async function operations.

    Logs the start, successful completion, and any errors for async functions.

    Args:
        operation_name: Name of the operation. If None, uses function name.

    Example:
        @log_async_operation("handle tool call")
        async def handle_tool(self, name, args):
            ...
    """
    def decorator(func: Callable) -> Callable:
        op_name = operation_name or func.__name__

        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            logger = logging.getLogger(func.__module__)

            logger.debug(f"Starting async: {op_name}")

            try:
                result = await func(*args, **kwargs)
                logger.debug(f"Completed async: {op_name}")
                return result

            except Exception as e:
                logger.error(f"Failed async: {op_name} - {e}")
                raise

        return wrapper

    return decorator


def log_method_call(logger: logging.Logger = None):
    """
    Decorator to log method entry and exit with arguments.

    Useful for debugging method calls.

    Args:
        logger: Optional logger instance. If None, creates from module.
    """
    def decorator(func: Callable) -> Callable:
        nonlocal logger
        if logger is None:
            logger = logging.getLogger(func.__module__)

        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Get self for instance methods
            self_repr = ""
            if args and hasattr(args[0], '__class__'):
                self_repr = f"{args[0].__class__.__name__}."

            logger.debug(
                f"Entering: {self_repr}{func.__name__}("
                f"args={len(args)-1 if args else 0}, "
                f"kwargs={list(kwargs.keys())})"
            )

            try:
                result = func(*args, **kwargs)
                logger.debug(f"Exiting: {self_repr}{func.__name__}")
                return result

            except Exception as e:
                logger.debug(f"Exception in: {self_repr}{func.__name__} - {e}")
                raise

        return wrapper

    return decorator