import logging
import os
from pathlib import Path
from rich.logging import RichHandler

# Constants
LOG_FORMAT = "%(message)s"
APP_DATA_DIR = Path.home() / "Library" / "Application Support" / "SmartOutlineProxy"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = APP_DATA_DIR / "app.log"

def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured rich logger for the given module name.
    """
    logger = logging.getLogger(name)
    
    # Avoid adding multiple handlers if the logger is already configured
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        # Console Handler (Rich)
        rich_handler = RichHandler(
            rich_tracebacks=True,
            markup=True,
            show_path=False
        )
        formatter = logging.Formatter(LOG_FORMAT)
        rich_handler.setFormatter(formatter)
        logger.addHandler(rich_handler)
        
        # File Handler (Plain text)
        file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
    return logger
