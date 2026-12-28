"""Structured JSON-lines logging for pipeline runs."""

from __future__ import annotations

import datetime
import json
import threading
from pathlib import Path

MAX_LOG_BYTES = 5_000_000


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


class NullLogger:
    """Logger used when no log file is configured (tests, pure functions)."""

    def event(self, event: str, **fields) -> dict:
        return {"ts": utc_now(), "event": event, **fields}

    def read_recent(self, limit: int = 100) -> list[dict]:
        return []


class StructuredLogger:
    """Append-only JSONL event log with size-based rotation.

    Logging must never break an asset pipeline, so write failures are swallowed
    and reflected in the return value of :meth:`event`.
    """

    def __init__(self, path: Path, max_bytes: int = MAX_LOG_BYTES):
        self.path = Path(path)
        self.max_bytes = max(1024, int(max_bytes))
        self._lock = threading.Lock()

    def _rotate_if_needed(self) -> None:
        try:
            if self.path.exists() and self.path.stat().st_size >= self.max_bytes:
                backup = self.path.with_suffix(self.path.suffix + ".1")
                self.path.replace(backup)
        except OSError:
            pass

    def event(self, event: str, **fields) -> dict:
        record = {"ts": utc_now(), "event": event, **fields}
        line = json.dumps(record, ensure_ascii=False, default=str)
        try:
            with self._lock:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self._rotate_if_needed()
                with self.path.open("a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
        except OSError:
            record["log_write_failed"] = True
        return record

    def read_recent(self, limit: int = 100) -> list[dict]:
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        events = []
        for line in lines[-max(0, limit):]:
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
        return events
