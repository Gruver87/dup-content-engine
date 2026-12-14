"""Local BGM inventory — soft catalog, no auto-vibe / no YouTube scrape."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from content_engine.pipeline import PACKAGE_ROOT

_AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}


def inventory_bgm(
    music_dir: Path | None = None,
    *,
    write_json: Path | None = None,
) -> dict[str, Any]:
    root = music_dir or (PACKAGE_ROOT / "assets" / "music")
    if not root.is_absolute():
        root = PACKAGE_ROOT / root
    rows: list[dict[str, Any]] = []
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix.lower() in _AUDIO_EXT:
                lic_path = p.with_suffix(p.suffix + ".license.json")
                lic: dict[str, Any] = {"license": "unknown_local"}
                if lic_path.is_file():
                    try:
                        lic = json.loads(lic_path.read_text(encoding="utf-8"))
                    except json.JSONDecodeError:
                        lic = {"license": "invalid_sidecar"}
                rows.append(
                    {
                        "path": p.relative_to(root).as_posix(),
                        "bytes": p.stat().st_size,
                        "license": lic.get("license") or "unknown_local",
                        "attribution": lic.get("attribution"),
                        "source_url": lic.get("source_url"),
                    }
                )
    report = {
        "schema": "dup.content_bgm_inventory.v1",
        "music_dir": str(root),
        "count": len(rows),
        "items": rows,
        "ok": True,
        "warn_empty": len(rows) == 0,
        "note": (
            "Local BGM catalog only — manual pick in brand/audio_bed. "
            "No auto-vibe, no YouTube scrape, unknown ≠ cleared rights"
        ),
    }
    if write_json is not None:
        write_json.parent.mkdir(parents=True, exist_ok=True)
        write_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        report["written"] = str(write_json)
    return report
