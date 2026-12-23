"""Task loader for FinAudit-Benchmark live pinned SEC EDGAR tasks."""

from __future__ import annotations

import json
from pathlib import Path

from finaudit.schema import BenchmarkTask

DEFAULT_TASKS_PATH = Path(__file__).parent / "live_tasks.json"


def load_tasks(path: Path | str | None = None) -> list[BenchmarkTask]:
    p = Path(path) if path is not None else DEFAULT_TASKS_PATH
    raw = json.loads(p.read_text(encoding="utf-8"))
    return [BenchmarkTask.model_validate(item) for item in raw]
