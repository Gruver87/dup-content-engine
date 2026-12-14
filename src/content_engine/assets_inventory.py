"""Local assets inventory — prefer owned/CC0 files before stock/pollinations."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from content_engine.pipeline import DEFAULT_ASSETS, PACKAGE_ROOT

_MEDIA_EXT = {".mp4", ".mov", ".webm", ".mkv", ".jpg", ".jpeg", ".png", ".webp", ".gif"}


def _sha256_short(path: Path, *, limit: int = 2_000_000) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        remaining = limit
        while remaining > 0:
            chunk = f.read(min(65536, remaining))
            if not chunk:
                break
            h.update(chunk)
            remaining -= len(chunk)
    return h.hexdigest()[:16]


def inventory_assets(
    assets_dir: Path | None = None,
    *,
    write_json: Path | None = None,
) -> dict[str, Any]:
    root = assets_dir or DEFAULT_ASSETS
    if not root.is_absolute():
        root = PACKAGE_ROOT / root
    rows: list[dict[str, Any]] = []
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in _MEDIA_EXT:
                continue
            rel = str(p.relative_to(root)).replace("\\", "/")
            license_sidecar = p.with_suffix(p.suffix + ".license.json")
            lic: dict[str, Any] = {
                "license": "unknown_local",
                "note": "Add sibling .license.json (CC0/owned) for honest packs",
            }
            if license_sidecar.is_file():
                try:
                    lic = json.loads(license_sidecar.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    lic = {"license": "invalid_sidecar", "path": str(license_sidecar)}
            rows.append(
                {
                    "path": rel,
                    "bytes": p.stat().st_size,
                    "sha256_16": _sha256_short(p),
                    "license": lic.get("license") or "unknown_local",
                    "attribution": lic.get("attribution"),
                    "source_url": lic.get("source_url"),
                }
            )
    report = {
        "schema": "dup.content_assets_inventory.v1",
        "assets_dir": str(root),
        "count": len(rows),
        "items": rows,
        "ok": True,
        "note": (
            "Local inventory only — not a rights clearance. "
            "Unknown license stays unknown in verified packs."
        ),
        "warn_empty": len(rows) == 0,
    }
    if write_json is not None:
        write_json.parent.mkdir(parents=True, exist_ok=True)
        write_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        report["written"] = str(write_json)
    return report
