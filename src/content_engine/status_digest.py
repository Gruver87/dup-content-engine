"""Local ops status — audit + jobs tail (never invents views)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from content_engine.journal import read_jobs
from content_engine.pipeline import PACKAGE_ROOT


def _tail_jsonl(path: Path, limit: int) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows[-limit:]


def build_status(
    *,
    audit_path: Path | None = None,
    jobs_limit: int = 10,
    audit_limit: int = 15,
) -> dict[str, Any]:
    audit = audit_path or (PACKAGE_ROOT / "audit.jsonl")
    audit_rows = _tail_jsonl(audit, audit_limit)
    jobs = read_jobs(limit=jobs_limit)

    allow = sum(1 for r in audit_rows if "allow" in str(r.get("event") or "").lower())
    refuse = sum(1 for r in audit_rows if "refuse" in str(r.get("event") or "").lower())
    publish = sum(1 for r in audit_rows if "publish" in str(r.get("event") or "").lower())

    latest_demo = PACKAGE_ROOT / "out" / "demo"
    packs = sorted(latest_demo.glob("verified_pack_*.json"), key=lambda p: p.stat().st_mtime) if latest_demo.is_dir() else []
    latest_pack = str(packs[-1]) if packs else None

    from content_engine.publish_evidence import read_last_publish
    from content_engine.publish_preflight import publish_next
    from content_engine.publish_status import publish_status

    pubs = publish_status()
    nxt = publish_next(probe=False)
    last = read_last_publish()
    last_summary = None
    if last.get("publish_id") or last.get("ok_file"):
        last_summary = {
            "publish_id": last.get("publish_id"),
            "mode": last.get("mode"),
            "status": last.get("status"),
            "dry_run": last.get("dry_run"),
            "mp4": last.get("mp4"),
            "ts": last.get("ts") or last.get("status_polled_at"),
            "path": last.get("path"),
        }
    return {
        "ok": True,
        "honesty": "Local evidence only — ALLOW ≠ growth; no invented metrics.",
        "audit": {
            "path": str(audit),
            "tail": audit_rows,
            "allow_events": allow,
            "refuse_events": refuse,
            "publish_events": publish,
        },
        "jobs": {"count": len(jobs), "tail": jobs},
        "latest_verified_pack": latest_pack,
        "publish": {
            "tiktok_ready": pubs["tiktok"]["ready"],
            "youtube_ready": pubs["youtube"]["ready"],
            "instagram_ready": pubs["instagram"]["ready"],
            "youtube_missing": pubs["youtube"].get("missing") or [],
            "instagram_missing": pubs["instagram"].get("missing") or [],
            "any_ready": pubs["any_ready"],
            "product_path": pubs.get("product_path"),
            "next": {
                "live_allowed_now": nxt.get("live_allowed_now"),
                "hours_remaining": nxt.get("hours_remaining"),
                "ready_at_utc": nxt.get("ready_at_utc"),
                "next_cmd": nxt.get("next_cmd"),
            },
            "last": last_summary,
            "note": pubs["honesty"],
        },
    }
