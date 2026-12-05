"""Central configuration, read from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass

try:  # optional convenience for local development
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


@dataclass(frozen=True)
class Settings:
    project: str
    raw_dataset: str
    location: str


def get_settings() -> Settings:
    project = os.environ.get("GCP_PROJECT_ID")
    if not project:
        raise RuntimeError("GCP_PROJECT_ID environment variable is required")
    return Settings(
        project=project,
        raw_dataset=os.environ.get("BQ_RAW_DATASET", "raw_ads"),
        location=os.environ.get("BQ_LOCATION", "US"),
    )
