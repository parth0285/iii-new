import os
import logging

LOG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../logs"))
LOG_FILE = os.path.join(LOG_DIR, "parser.log")

def setup_logger():
    """Configure logger to print to stdout and write to logs/parser.log."""
    os.makedirs(LOG_DIR, exist_ok=True)
    
    logger = logging.getLogger("parser")
    logger.setLevel(logging.DEBUG)
    
    # Avoid duplicate handlers if setup_logger is called multiple times
    if logger.handlers:
        return logger
        
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(filename)s:%(lineno)d | %(message)s"
    )
    
    # File handler
    file_handler = logging.FileHandler(LOG_FILE)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    
    # Stream handler (console)
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    
    return logger

# Initialize logging when module is loaded
logger = setup_logger()
