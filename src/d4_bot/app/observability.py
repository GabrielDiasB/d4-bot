"""Structured operational logging that rejects private payload fields."""

from __future__ import annotations

import json
import logging

_FORBIDDEN = {
    "token",
    "secret",
    "audio",
    "pcm",
    "transcript",
    "transcription",
    "content",
    "question",
}


class SafeJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        fields = {
            k: v
            for k, v in record.__dict__.items()
            if k not in _FORBIDDEN and k in {"event", "session_id", "code", "next_action", "job_id"}
        }
        return json.dumps(
            {"level": record.levelname, "message": record.getMessage(), **fields}, default=str
        )


def configure_logging(logger: logging.Logger | None = None) -> logging.Logger:
    logger = logger or logging.getLogger("d4_bot")
    handler = logging.StreamHandler()
    handler.setFormatter(SafeJsonFormatter())
    logger.handlers[:] = [handler]
    logger.setLevel(logging.INFO)
    return logger
