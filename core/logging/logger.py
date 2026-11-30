"""Structured logging with JSONL file output and an in-memory ring buffer."""

from __future__ import annotations

import json
import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Lock
from typing import Callable


@dataclass(frozen=True)
class LogEntry:
    """Structured log entry stored in the in-memory ring buffer."""

    timestamp: str
    level: str
    logger_name: str
    message: str


class JsonlFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


class InMemoryLogBufferHandler(logging.Handler):
    """Thread-safe bounded ring buffer for live UI log inspection."""

    def __init__(self, maxlen: int = 1000) -> None:
        super().__init__()
        self._entries: deque[LogEntry] = deque(maxlen=maxlen)
        self._lock = Lock()
        self._listeners: list[Callable[[LogEntry], None]] = []

    def emit(self, record: logging.LogRecord) -> None:
        entry = LogEntry(
            timestamp=datetime.fromtimestamp(record.created, tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            level=record.levelname,
            logger_name=record.name,
            message=record.getMessage(),
        )
        with self._lock:
            self._entries.append(entry)
            listeners = list(self._listeners)
        for callback in listeners:
            try:
                callback(entry)
            except Exception:
                pass

    def get_entries(self, min_level: str | None = None) -> list[LogEntry]:
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL,
        }
        threshold = level_map.get(min_level or "DEBUG", logging.DEBUG)
        with self._lock:
            return [
                e for e in self._entries if level_map.get(e.level, logging.INFO) >= threshold
            ]

    def add_listener(self, callback: Callable[[LogEntry], None]) -> None:
        with self._lock:
            if callback not in self._listeners:
                self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[LogEntry], None]) -> None:
        with self._lock:
            if callback in self._listeners:
                self._listeners.remove(callback)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


_GLOBAL_BUFFER_HANDLER: InMemoryLogBufferHandler | None = None


def get_log_buffer() -> InMemoryLogBufferHandler:
    global _GLOBAL_BUFFER_HANDLER
    if _GLOBAL_BUFFER_HANDLER is None:
        _GLOBAL_BUFFER_HANDLER = InMemoryLogBufferHandler()
    return _GLOBAL_BUFFER_HANDLER


def configure_logging(log_dir: Path, level: str = "INFO") -> logging.Logger:
    """Configure application logging with rotating text + JSONL files and memory buffer."""
    log_dir.mkdir(parents=True, exist_ok=True)
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    root_logger = logging.getLogger("ai_music_studio")
    root_logger.setLevel(numeric_level)
    root_logger.propagate = False

    # Avoid duplicating handlers if called multiple times.
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)
        if not isinstance(handler, InMemoryLogBufferHandler):
            try:
                handler.close()
            except Exception:
                pass

    text_handler = RotatingFileHandler(
        log_dir / "studio.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    text_handler.setLevel(numeric_level)
    text_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )

    jsonl_handler = RotatingFileHandler(
        log_dir / "studio.jsonl",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    jsonl_handler.setLevel(numeric_level)
    jsonl_handler.setFormatter(JsonlFormatter())

    buffer_handler = get_log_buffer()
    buffer_handler.setLevel(numeric_level)

    root_logger.addHandler(text_handler)
    root_logger.addHandler(jsonl_handler)
    root_logger.addHandler(buffer_handler)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"ai_music_studio.{name}")
