from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


def _to_int(value: str, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default

@dataclass(frozen=True)
class Settings:
    app_name: str
    export_dir: str
    analytics_path: str
    max_upload_size_mb: int
    shortlist_threshold: int
    review_threshold: int

    @staticmethod
    def from_env() -> "Settings":
        shortlist_threshold = max(50, _to_int(os.getenv("SHORTLIST_THRESHOLD", "75"), 75))
        review_threshold = max(1, _to_int(os.getenv("REVIEW_THRESHOLD", "55"), 55))
        if review_threshold >= shortlist_threshold:
            review_threshold = shortlist_threshold - 1

        return Settings(
            app_name=os.getenv("APP_NAME", "Hiring AI Screener"),
            export_dir=os.getenv("EXPORT_DIR", "data/exports"),
            analytics_path=os.getenv("ANALYTICS_PATH", "data/screening_runs.json"),
            max_upload_size_mb=max(1, _to_int(os.getenv("MAX_UPLOAD_SIZE_MB", "8"), 8)),
            shortlist_threshold=shortlist_threshold,
            review_threshold=review_threshold,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
