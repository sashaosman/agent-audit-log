"""Sinks: where audit records go.

The default sink is JSON Lines on disk, one record per line, which every log
pipeline already knows how to read. A memory sink is included for tests.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Protocol


class Sink(Protocol):
    def write(self, record: dict) -> None: ...


class JsonlSink:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, record: dict) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")


class MemorySink:
    def __init__(self) -> None:
        self.records: list[dict] = []

    def write(self, record: dict) -> None:
        self.records.append(record)


def record_to_dict(record) -> dict:
    return asdict(record)
