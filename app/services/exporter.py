from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from app.schemas import ScreeningResult


class CsvExporter:
    def __init__(self, export_dir: Path):
        self.export_dir = export_dir
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def export(self, role_id: str, rows: list[ScreeningResult]) -> str | None:
        if not rows:
            return None

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        file_name = f"screening_{role_id}_{stamp}.csv"
        destination = self.export_dir / file_name

        with destination.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "candidate_name",
                    "role_id",
                    "score",
                    "decision",
                    "matched_skills",
                    "missing_must_have",
                    "missing_nice_to_have",
                    "extracted_years",
                    "summary",
                ]
            )
            for row in rows:
                writer.writerow(
                    [
                        row.candidate_name,
                        row.role_id,
                        row.score,
                        row.decision,
                        "|".join(row.matched_skills),
                        "|".join(row.missing_must_have),
                        "|".join(row.missing_nice_to_have),
                        row.extracted_years,
                        row.summary,
                    ]
                )
        return str(destination)
