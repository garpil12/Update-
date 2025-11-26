import logging
import os
import sys
import time
from typing import Optional

_logger_cache = {}


class LuciferLogger:
    def __init__(self, module_name="Protect", reboot_callback=None):
        self.logger = logging.getLogger(module_name)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        if not self.logger.handlers:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(self._get_formatter())

            if reboot_callback is None:
                reboot_callback = self.rebooted

            connection_handler = self.ConnectionHandler(reboot_callback)

            self.logger.addHandler(console_handler)
            self.logger.addHandler(connection_handler)

        self._suppress_library_logs()

    def _suppress_library_logs(self):
        libraries = {
            "pyrogram": logging.WARNING,
            "pyrogram.client": logging.ERROR,
            "pyrogram.session.session": logging.CRITICAL,
            "aiorun": logging.ERROR,
            "MukeshAPI": logging.ERROR,
            "pytgcalls": logging.WARNING,
            "pymongo": logging.WARNING,
            "httpx": logging.WARNING,
            "aiohttp": logging.WARNING,
            "asyncio": logging.CRITICAL,
        }
        for lib, level in libraries.items():
            logging.getLogger(lib).setLevel(level)

    def rebooted(self):
        print("» Rebooting the system ..")
        os.execl("/bin/bash", "bash", "start.sh")

    class ConnectionHandler(logging.Handler):
        def __init__(self, reboot_callback):
            super().__init__()
            self.reboot_callback = reboot_callback
            self._last_reboot = 0

        def emit(self, record):
            msg = record.getMessage()
            error_keywords = [
                "ConnectionResetError",
                "OSError",
                "socket",
                "Request timed out",
                "Broken pipe",
            ]
            if any(keyword in msg for keyword in error_keywords):
                now = time.time()
                if now - self._last_reboot > 60:
                    self._last_reboot = now
                    self.reboot_callback()

    def _get_formatter(self):
        return logging.Formatter("[%(name)s] [%(levelname)s] » %(message)s")

    def info(self, message):
        self.logger.info(message)

    def warning(self, message):
        self.logger.warning(message)

    def debug(self, message):
        self.logger.debug(message)

    def error(self, message):
        self.logger.error(message)

    def critical(self, message):
        self.logger.critical(message)


def logger(name: Optional[str] = "Protect") -> LuciferLogger:
    if name not in _logger_cache:
        _logger_cache[name] = LuciferLogger(name)
    return _logger_cache[name]
