"""
Setup module for configuring logging and loading environment variables.

This module ensures that environment variables are loaded before
application setup and configures rich logging handler for standardized
output.
"""
import os
import logging
from rich.logging import RichHandler
from src.config.config_env import load_environment


def setup() -> None:
    """
    Initializes the application environment and logging configuration.

    Automatically runs when the module is imported.

    Loads environment variables using load_environment() and then configures
    the standard Python logging system using RichHandler.
    """
    # This runs AUTOMATICALLY the moment your module is touched
    load_environment()

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        # stream=sys.stdout,
        handlers=[RichHandler(rich_tracebacks=True,
                              markup=False)],
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
