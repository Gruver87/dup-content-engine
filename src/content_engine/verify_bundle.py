"""Offline verify-bundle — SHA256SUMS + required evidence files. No network."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

REQUIRED_HINTS = (
    "verified_pack",
    ".mp4",
    "README",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_sha256sums(folder: Path, *, exclude_names: set[str] | None = None) -> Path:
    exclude = exclude_names or {"SHA256SUMS", "verify_report.json"}
    rows: list[str] = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        if p.name in exclude:
            continue
        rel = p.relative_to(folder).as_posix()
        rows.append(f"{_sha256_file(p)}  {rel}")
    out = folder / "SHA256SUMS"
    out.write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
    return out


def verify_bundle(folder: Path) -> dict[str, Any]:
    if not folder.is_dir():
        return {"ok": False, "error": "bundle folder missing", "exit_hint": 2}

    missing: list[str] = []
    tampered: list[str] = []
    drift: list[str] = []
    files = [p for p in folder.rglob("*") if p.is_file()]

    has_mp4 = any(p.suffix.lower() == ".mp4" for p in files)
    has_pack = any("verified_pack" in p.name for p in files)
    if not has_mp4:
        missing.append("*.mp4")
    if not has_pack:
        missing.append("verified_pack_*.json")

    sums_path = folder / "SHA256SUMS"
    if not sums_path.is_file():
        write_sha256sums(folder)
        drift.append("SHA256SUMS was missing — regenerated (re-run to confirm stable)")

    expected: dict[str, str] = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        expected[parts[1].replace("\\", "/")] = parts[0].lower()

    for rel, digest in expected.items():
        path = folder / rel
        if not path.is_file():
            missing.append(rel)
            continue
        got = _sha256_file(path).lower()
        if got != digest:
            tampered.append(rel)

    # files on disk not listed
    for p in files:
        if p.name in {"SHA256SUMS", "verify_report.json"}:
            continue
        rel = p.relative_to(folder).as_posix()
        if rel not in expected:
            drift.append(f"unlisted:{rel}")

    ok = not missing and not tampered
    report = {
        "schema": "dup.content_verify_bundle.v1",
        "ok": ok,
        "folder": str(folder),
        "missing": missing,
        "tampered": tampered,
        "drift": drift,
        "files": len(files),
        "note": (
            "Offline integrity check only — not virality, rights clearance, or PASS"
        ),
    }
    out = folder / "verify_report.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    report["written"] = str(out)
    return report
