from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.schemas import ScreeningResult


class AnalyticsStore:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def _load_unlocked(self) -> list[dict]:
        raw = self.path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        payload = json.loads(raw)
        return payload if isinstance(payload, list) else []

    def _save_unlocked(self, rows: list[dict]) -> None:
        self.path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    def load_runs(self) -> list[dict]:
        with self.lock:
            return self._load_unlocked()

    def add_run(
        self,
        role_id: str,
        required_years: int,
        job_description: str,
        results: list[ScreeningResult],
    ) -> str:
        run_id = str(uuid.uuid4())
        row = {
            "run_id": run_id,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "role_id": role_id,
            "required_years": required_years,
            "job_description_len": len(job_description or ""),
            "results": [result.model_dump() for result in results],
        }
        with self.lock:
            data = self._load_unlocked()
            data.append(row)
            self._save_unlocked(data)
        return run_id
