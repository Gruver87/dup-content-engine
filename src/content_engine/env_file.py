"""Minimal .env loader — no python-dotenv dependency; never prints values."""

from __future__ import annotations

import os
from pathlib import Path

from content_engine.pipeline import PACKAGE_ROOT


def load_dotenv(path: Path | None = None, *, override: bool = False) -> Path | None:
    """Load KEY=VAL lines into os.environ. Skips comments/blank. Returns path if read.

    TIKTOK_* credentials are then overlaid from Windows Credential Manager (highest priority, shared
    with DUP Presenter). A Credential Manager read error is raised, not ignored.
    """
    dest = path or (PACKAGE_ROOT / ".env")
    if dest.is_file():
        for raw in dest.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if not key:
                continue
            if override or key not in os.environ:
                os.environ[key] = val
    from content_engine.tiktok_credstore import read_all

    for key, value in read_all().items():
        os.environ[key] = value
    return dest if dest.is_file() else None
