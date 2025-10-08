import logging
import colorlog
import sys

def setup_logger(name: str) -> logging.Logger:
    """Setup a logger with colored output and duplicate prevention."""
    logger = logging.getLogger(name)
    
    # Return existing logger if already configured
    if logger.handlers:
        return logger
        
    # Reset logger to prevent duplicate handlers
    logger.handlers = []
    logger.propagate = False
    
    # Create console handler with color formatting
    handler = colorlog.StreamHandler(sys.stdout)
    handler.setFormatter(colorlog.ColoredFormatter(
        '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        log_colors={
            'DEBUG': 'cyan',
            'INFO': 'green',
            'WARNING': 'yellow',
            'ERROR': 'red',
            'CRITICAL': 'red,bg_white',
        }
    ))
    
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    return logger