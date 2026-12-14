"""Preflight before live TikTok inbox — daily cap + min gap + inbox_ready."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from content_engine.pipeline import DEFAULT_POLICY, PACKAGE_ROOT
from content_engine.policy import load_policy


def _parse_ts(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None


def audit_publish_stats(
    audit_path: Path | None = None,
) -> dict[str, Any]:
    path = audit_path or (PACKAGE_ROOT / "audit.jsonl")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    posted_today = 0
    last_ts: datetime | None = None
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("event") != "publish_allow":
                continue
            if str(row.get("day")) == today:
                posted_today += 1
            ts = _parse_ts(str(row.get("ts") or ""))
            if ts and (last_ts is None or ts > last_ts):
                last_ts = ts
    return {
        "audit": str(path),
        "posted_today": posted_today,
        "last_publish_ts": last_ts.isoformat() if last_ts else None,
    }


def publish_preflight(
    *,
    live: bool = False,
    probe: bool = True,
    audit_path: Path | None = None,
    policy_path: Path | None = None,
) -> dict[str, Any]:
    """
    Fail-closed for live inbox when daily_cap / min_gap / inbox_ready fail.
    Dry-run path returns warnings instead of hard refuse.
    """
    pol = load_policy(policy_path or DEFAULT_POLICY)
    pub = pol.get("policy") or pol
    # policy.toml has [policy] max_posts / min_gap at top-level table "policy"
    max_day = int(pub.get("max_posts_per_day") or 8)
    min_gap_h = float(pub.get("min_gap_hours") or 0.0)

    stats = audit_publish_stats(audit_path)
    checks: list[dict[str, Any]] = []

    daily_ok = stats["posted_today"] < max_day
    checks.append(
        {
            "name": "daily_cap",
            "ok": daily_ok,
            "detail": f"posted_today={stats['posted_today']} max={max_day}",
            "hard": True,
        }
    )

    gap_ok = True
    gap_detail = "no prior publish_allow"
    if stats["last_publish_ts"] and min_gap_h > 0:
        last = _parse_ts(stats["last_publish_ts"])
        if last:
            hours = (datetime.now(timezone.utc) - last.astimezone(timezone.utc)).total_seconds() / 3600.0
            gap_ok = hours >= min_gap_h
            gap_detail = f"hours_since_last={hours:.2f} min_gap={min_gap_h}"
    checks.append(
        {
            "name": "min_gap",
            "ok": gap_ok,
            "detail": gap_detail,
            "hard": True,
        }
    )

    inbox_ready = None
    probe_report = None
    if probe:
        from content_engine.tiktok_probe import probe_tiktok

        probe_report = probe_tiktok()
        inbox_ready = bool(probe_report.get("inbox_ready") or probe_report.get("ok"))
        checks.append(
            {
                "name": "inbox_ready",
                "ok": inbox_ready,
                "detail": (
                    f"has_video_upload={probe_report.get('has_video_upload')} "
                    f"creator_info_ok={probe_report.get('creator_info_ok')}"
                ),
                "hard": True,
            }
        )

    hard_fail = [c for c in checks if c.get("hard") and not c.get("ok")]
    ok = len(hard_fail) == 0
    refuse_live = live and not ok
    return {
        "schema": "dup.content_publish_preflight.v1",
        "ok": ok,
        "live": live,
        "refuse_live": refuse_live,
        "checks": checks,
        "stats": stats,
        "limits": {"max_posts_per_day": max_day, "min_gap_hours": min_gap_h},
        "probe": (
            {
                k: probe_report.get(k)
                for k in (
                    "ok",
                    "inbox_ready",
                    "has_video_upload",
                    "has_video_publish",
                    "error_code",
                )
                if probe_report and probe_report.get(k) is not None
            }
            if probe_report
            else None
        ),
        "honesty": (
            "Preflight = local audit + TikTok scope probe — not virality. "
            "Product path = inbox/входящие."
        ),
        "fix_hint": (
            None
            if ok
            else "Wait for min_gap / lower daily posts / fix video.upload OAuth before --live"
        ),
    }


def publish_next(
    *,
    audit_path: Path | None = None,
    policy_path: Path | None = None,
    probe: bool = True,
) -> dict[str, Any]:
    """When the next live inbox is allowed (hours remaining)."""
    pre = publish_preflight(
        live=True, probe=probe, audit_path=audit_path, policy_path=policy_path
    )
    min_gap_h = float((pre.get("limits") or {}).get("min_gap_hours") or 0)
    last_ts = _parse_ts((pre.get("stats") or {}).get("last_publish_ts"))
    now = datetime.now(timezone.utc)
    hours_remaining = 0.0
    ready_at = None
    if last_ts and min_gap_h > 0:
        elapsed = (now - last_ts.astimezone(timezone.utc)).total_seconds() / 3600.0
        hours_remaining = max(0.0, min_gap_h - elapsed)
        if hours_remaining > 0:
            from datetime import timedelta

            ready_at = (now + timedelta(hours=hours_remaining)).isoformat()
    live_ok = bool(pre.get("ok"))
    honesty = "Countdown from local audit only — not TikTok rate-limit oracle."
    if not probe:
        honesty += " inbox_ready not probed (soft mode)."
    return {
        "schema": "dup.content_publish_next.v1",
        "ok": True,
        "live_allowed_now": live_ok,
        "hours_remaining": round(hours_remaining, 2),
        "ready_at_utc": ready_at,
        "preflight_ok": live_ok,
        "probe": probe,
        "checks": pre.get("checks"),
        "limits": pre.get("limits"),
        "stats": pre.get("stats"),
        "next_cmd": (
            "python -m content_engine publish inbox --live"
            if live_ok and probe
            else (
                "python -m content_engine publish preflight  # confirm inbox_ready"
                if live_ok and not probe
                else "python -m content_engine publish preflight  # wait min_gap"
            )
        ),
        "honesty": honesty,
        "product_path": "inbox",
    }
