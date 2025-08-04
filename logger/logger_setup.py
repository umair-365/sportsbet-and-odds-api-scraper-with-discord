import logging
from logging.handlers import RotatingFileHandler
import os
from datetime import datetime


def cleanup_old_logs(directory: str = "logs", max_files: int = 20):
    log_files = sorted(
        [f for f in os.listdir(directory) if f.startswith("project_log")],
        key=lambda f: os.path.getctime(os.path.join(directory, f))
    )

    while len(log_files) > max_files:
        os.remove(os.path.join(directory, log_files.pop(0)))


def setup_logger(name: str = "project_logger"):
    # Create logs directory
    os.makedirs("logs", exist_ok=True)

    cleanup_old_logs()
    # Create new log file for each run
    current_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_file = f"logs/project_log_{current_time}.log"

    # Rotating file handler
    handler = RotatingFileHandler(log_file, maxBytes=50*1024*1024, backupCount=3)

    # Include filename in the format
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers if logger is already configured
    if not logger.handlers:
        logger.addHandler(handler)
        logger.propagate = False

    return logger
