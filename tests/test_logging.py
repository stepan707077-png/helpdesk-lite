"""Тесты настройки журналирования."""

import logging
import tempfile
import unittest
from pathlib import Path

from src.utils.logging_setup import get_logger, setup_logging


def _close(logger):
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


class LoggingTests(unittest.TestCase):
    def test_creates_log_file_and_writes_message(self):
        with tempfile.TemporaryDirectory() as directory:
            logger = setup_logging(directory, "INFO")
            try:
                get_logger("test").info("Проверка журнала")
                for handler in logger.handlers:
                    handler.flush()
                log_file = Path(directory) / "application.log"
                self.assertTrue(log_file.exists())
                self.assertIn("Проверка журнала", log_file.read_text(encoding="utf-8"))
            finally:
                _close(logger)

    def test_respects_level(self):
        with tempfile.TemporaryDirectory() as directory:
            logger = setup_logging(directory, "WARNING")
            try:
                self.assertEqual(logger.level, logging.WARNING)
                get_logger("test").info("Не должно попасть в файл")
                for handler in logger.handlers:
                    handler.flush()
                text = (Path(directory) / "application.log").read_text(encoding="utf-8")
                self.assertNotIn("Не должно попасть", text)
            finally:
                _close(logger)


if __name__ == "__main__":
    unittest.main()
