import sys
from pathlib import Path
from loguru import logger
from app.config.settings import settings


def setup_logging():
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)

    logger.remove()

    # Console logger
    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    )

    # General app log file
    logger.add(
        log_dir / "app.log",
        rotation="10 MB",
        retention="30 days",
        level=settings.LOG_LEVEL,
        enqueue=True,
    )

    # Audit & Error log file
    logger.add(
        log_dir / "errors.log",
        rotation="10 MB",
        retention="60 days",
        level="ERROR",
        enqueue=True,
    )

    logger.info(f"Logging initialized. Level: {settings.LOG_LEVEL}")
    return logger
