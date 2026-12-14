"""Local publish evidence — last TikTok inbox result (no secrets)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from content_engine.pipeline import PACKAGE_ROOT

EVIDENCE_DIR = PACKAGE_ROOT / "out" / "publish"
LAST_PATH = EVIDENCE_DIR / "last_publish.json"
LAST_DRY_PATH = EVIDENCE_DIR / "last_dry_run.json"
HISTORY_PATH = EVIDENCE_DIR / "publish_history.jsonl"
README_PATH = EVIDENCE_DIR / "README.txt"


def ensure_publish_readme() -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    README_PATH.write_text(
        "DUP Content Engine — publish evidence\n"
        "====================================\n"
        "last_publish.json     — last LIVE TikTok inbox result (never clobbered by dry-run)\n"
        "last_dry_run.json     — last dry-run breadcrumb\n"
        "publish_history.jsonl — append-only local history (no secrets)\n"
        "\n"
        "Product path = TikTok inbox/входящие (not feed).\n"
        "CLI: python -m content_engine publish last|fetch|preflight|inbox [--live]\n"
        "ALLOW ≠ growth. Official API only — no cookie bots.\n",
        encoding="utf-8",
    )
    return README_PATH


def _safe_row(result: dict[str, Any]) -> dict[str, Any]:
    safe = {
        k: result.get(k)
        for k in (
            "ok",
            "dry_run",
            "platform",
            "mode",
            "product_path",
            "publish_id",
            "mp4",
            "bytes",
            "caption",
            "message",
            "note",
            "selected",
            "error",
            "status",
            "status_poll",
        )
        if k in result or result.get(k) is not None
    }
    for bad in list(safe):
        if "token" in bad.lower() or "secret" in bad.lower():
            safe.pop(bad, None)
    return {
        "ts": datetime.now(timezone.utc).isoformat(),
        "schema": "dup.content_publish_evidence.v1",
        **safe,
    }


def record_publish(result: dict[str, Any]) -> dict[str, Any]:
    """Persist evidence. Dry-run never overwrites a live last_publish.json."""
    ensure_publish_readme()
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    row = _safe_row(result)
    is_dry = bool(row.get("dry_run"))
    with HISTORY_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

    written: list[str] = [str(HISTORY_PATH)]
    if is_dry:
        LAST_DRY_PATH.write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
        written.append(str(LAST_DRY_PATH))
        # Preserve live pointer if present
        preserved = False
        if LAST_PATH.is_file():
            try:
                prev = json.loads(LAST_PATH.read_text(encoding="utf-8"))
                if prev.get("dry_run") is False and prev.get("publish_id"):
                    preserved = True
            except json.JSONDecodeError:
                pass
        return {
            "ok": True,
            "written": written,
            "last_path": str(LAST_PATH) if preserved else str(LAST_DRY_PATH),
            "preserved_live": preserved,
            "publish_id": row.get("publish_id"),
            "note": "dry-run → last_dry_run.json only (live last_publish preserved)",
        }

    LAST_PATH.write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
    written.append(str(LAST_PATH))
    return {
        "ok": True,
        "written": written,
        "last_path": str(LAST_PATH),
        "preserved_live": False,
        "publish_id": row.get("publish_id"),
    }


def restore_last_live_from_history() -> dict[str, Any]:
    """Rewrite last_publish.json from newest live history row (repair dry-run clobber)."""
    if not HISTORY_PATH.is_file():
        return {"ok": False, "error": "no history"}
    live_row: dict[str, Any] | None = None
    for line in HISTORY_PATH.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("dry_run") is False and row.get("publish_id"):
            live_row = row
    if not live_row:
        return {"ok": False, "error": "no live row in history"}
    ensure_publish_readme()
    LAST_PATH.write_text(json.dumps(live_row, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "written": str(LAST_PATH),
        "publish_id": live_row.get("publish_id"),
        "status": live_row.get("status"),
    }


def read_last_publish() -> dict[str, Any]:
    if not LAST_PATH.is_file():
        return {
            "ok": False,
            "error": "no last_publish.json yet",
            "path": str(LAST_PATH),
            "honesty": "Evidence appears after a live (or recorded) publish",
        }
    try:
        data = json.loads(LAST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"ok": False, "error": "last_publish unreadable", "path": str(LAST_PATH)}
    data["path"] = str(LAST_PATH)
    data["ok_file"] = True
    return data


def sync_status_into_last(status_report: dict[str, Any]) -> dict[str, Any]:
    """Merge status/fetch into last_publish when publish_id matches."""
    last = read_last_publish()
    if not last.get("publish_id"):
        return {"ok": False, "error": "no last publish_id", "status": status_report}
    if status_report.get("publish_id") and status_report.get("publish_id") != last.get(
        "publish_id"
    ):
        return {
            "ok": False,
            "error": "publish_id mismatch",
            "last": last.get("publish_id"),
            "status": status_report,
        }
    last["status"] = status_report.get("status")
    last["status_poll"] = {
        k: status_report.get(k)
        for k in ("ok", "status", "fail_reason", "http_status", "data")
        if status_report.get(k) is not None
    }
    last["status_polled_at"] = datetime.now(timezone.utc).isoformat()
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    LAST_PATH.write_text(json.dumps(last, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "written": str(LAST_PATH), "last": last}
