import os
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def load_environment() -> Path:
    """
    Loads environment variables from a .env file based on the
    APP_ENV setting.

    Determines the environment (defaulting to 'development'),
    constructs the expected .env filename (e.g., .env.development),
    and loads the variables if the file exists.

    Returns:
        Path: The file path of the loaded environment file.

    Raises:
        SystemExit: If the required environment file is not found.
    """
    env = os.getenv("APP_ENV", "development")
    filename = f".env.{env}"
    filepath = Path(os.getcwd()) / "src" / filename
    if filepath.exists():
        load_dotenv(dotenv_path=filepath)
    else:
        logger.critical(".env for this project not found: "
                        "please verify that main script is launched from root."
                        " Exiting.")
        sys.exit(1)
    return filepath
