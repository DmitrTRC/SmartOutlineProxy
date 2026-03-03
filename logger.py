import logging
from rich.logging import RichHandler

# Constants
LOG_FORMAT = "%(message)s"

def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured rich logger for the given module name.
    """
    logger = logging.getLogger(name)
    
    # Avoid adding multiple handlers if the logger is already configured
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        rich_handler = RichHandler(
            rich_tracebacks=True,
            markup=True,
            show_path=False
        )
        formatter = logging.Formatter(LOG_FORMAT)
        rich_handler.setFormatter(formatter)
        logger.addHandler(rich_handler)
        
    return logger
