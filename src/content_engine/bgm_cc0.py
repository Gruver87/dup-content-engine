"""Ensure procedural CC0 soft bed exists under assets/music (no YouTube scrape)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from content_engine.audio_bed import generate_soft_bed
from content_engine.pipeline import PACKAGE_ROOT

BED_NAME = "dup_soft_bed_98hz.mp3"
LICENSE_NAME = "dup_soft_bed_98hz.mp3.license.json"


def ensure_cc0_soft_bed(
    music_dir: Path | None = None,
    *,
    duration_sec: float = 60.0,
) -> dict[str, Any]:
    root = music_dir or (PACKAGE_ROOT / "assets" / "music")
    root.mkdir(parents=True, exist_ok=True)
    bed = root / BED_NAME
    lic = root / LICENSE_NAME
    created = False
    if not bed.is_file() or bed.stat().st_size < 1000:
        generate_soft_bed(bed, duration_sec)
        created = True
    license_doc = {
        "license": "CC0-1.0",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "attribution": "DUP Labs — procedural sine bed (ffmpeg lavfi), no third-party sample",
        "source_url": None,
        "origin": "self_generated",
        "note": "Generated locally; not scraped from YouTube/stock packs",
    }
    lic.write_text(json.dumps(license_doc, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": bed.is_file(),
        "created": created,
        "path": str(bed),
        "license_path": str(lic),
        "license": "CC0-1.0",
        "note": "Procedural CC0 bed for local BGM — no auto-vibe, no donor scrape",
    }
