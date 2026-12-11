"""Настройка журналирования приложения."""

import logging
from pathlib import Path

LOGGER_NAME = "helpdesk"
_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(log_dir, level: str = "INFO") -> logging.Logger:
    """Настроить файловый и консольный обработчики журнала."""
    directory = Path(log_dir)
    directory.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(getattr(logging, str(level).upper(), logging.INFO))
    logger.propagate = False
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)
    formatter = logging.Formatter(_FORMAT)
    file_handler = logging.FileHandler(directory / "application.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger


def get_logger(name: str) -> logging.Logger:
    """Вернуть дочерний журнал приложения."""
    return logging.getLogger(f"{LOGGER_NAME}.{name}")
