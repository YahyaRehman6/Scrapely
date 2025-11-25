import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "scrapingly"

    INACTIVITY_TIMEOUT: int = 900
    LOG_DIR: Optional[str] = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.LOG_DIR:
            parent_dir = Path(__file__).resolve().parent.parent
            self.LOG_DIR = str(parent_dir / "logs")


settings = Settings()


def setup_logger():
    logger = logging.getLogger(settings.APP_NAME)
    logger.setLevel(logging.INFO)

    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{settings.APP_NAME}-{datetime.now().strftime('%Y-%m-%d')}.log"

    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger.info("Running in DEBUG mode. Logging to console and file.")
    return logger


logger = setup_logger()
