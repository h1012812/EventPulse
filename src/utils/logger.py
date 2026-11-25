import logging
from pathlib import Path

# Default log directory and file path
LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "pipeline.log"


def get_logger(name: str = "eventpulse", log_file: Path = LOG_FILE) -> logging.Logger:
    # Create logs directory automatically if it does not exist
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # Avoid attaching duplicate handlers if get_logger is called multiple times
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler for real-time terminal feedback
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # File handler to persist pipeline execution history and errors
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


if __name__ == "__main__":
    # Smoke test logger setup
    test_logger = get_logger("ingest_csv")
    test_logger.info("Logger initialized successfully")