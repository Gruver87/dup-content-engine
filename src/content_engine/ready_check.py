"""Honest 'ready to ship' checklist — ALLOW artifacts only, not growth."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _pack_allowed(pack: dict[str, Any]) -> bool:
    gate = pack.get("gate") or {}
    if isinstance(gate, dict) and (gate.get("allowed") is True or gate.get("detail") == "ALLOW"):
        return True
    return pack.get("allowed") is True


def check_ready(
    *,
    mp4: Path | None = None,
    pack_path: Path | None = None,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Fail-closed checklist for manual upload readiness.
    Pass explicit mp4+pack, or an out_dir containing latest verified_pack_*.json.
    """
    checks: list[dict[str, Any]] = []

    if out_dir and out_dir.is_dir() and (pack_path is None or mp4 is None):
        packs = sorted(
            list(out_dir.glob("verified_pack_*.json"))
            + list(out_dir.glob("**/verified_pack_*.json")),
            key=lambda p: p.stat().st_mtime,
        )
        # de-dupe paths
        seen_p: set[str] = set()
        uniq_packs: list[Path] = []
        for p in packs:
            k = str(p.resolve())
            if k in seen_p:
                continue
            seen_p.add(k)
            uniq_packs.append(p)
        packs = uniq_packs
        if packs and pack_path is None:
            pack_path = packs[-1]
        if mp4 is None and pack_path and pack_path.is_file():
            try:
                pack = json.loads(pack_path.read_text(encoding="utf-8"))
                cand = Path(str(pack.get("output_mp4") or pack.get("mp4") or ""))
                if not cand.is_file():
                    # sibling naming: verified_pack_{run}.json → {run}.mp4
                    rid = pack_path.name.replace("verified_pack_", "").replace(".json", "")
                    cand = out_dir / f"{rid}.mp4"
                if cand.is_file():
                    mp4 = cand
            except (OSError, json.JSONDecodeError):
                pass

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    add("mp4", bool(mp4 and mp4.is_file()), str(mp4) if mp4 else "missing")
    if mp4 and mp4.is_file():
        add("mp4_size", mp4.stat().st_size > 250_000, f"{mp4.stat().st_size} bytes")

    pack: dict[str, Any] | None = None
    if pack_path and pack_path.is_file():
        try:
            pack = json.loads(pack_path.read_text(encoding="utf-8"))
            add("pack", True, str(pack_path))
            add("gate_allow", _pack_allowed(pack), str((pack.get("gate") or {}).get("detail")))
        except json.JSONDecodeError:
            add("pack", False, "unreadable")
            add("gate_allow", False, "no pack")
    else:
        add("pack", False, "missing")
        add("gate_allow", False, "no pack")

    # Sidecars next to mp4
    srt = mp4.with_suffix(".srt") if mp4 else None
    thumb = Path(str(mp4).replace(".mp4", ".thumb.jpg")) if mp4 else None
    add("srt", bool(srt and srt.is_file()), str(srt) if srt else "")
    add("thumb", bool(thumb and thumb.is_file()), str(thumb) if thumb else "")

    copy_txt = None
    if out_dir and (out_dir / "COPY.txt").is_file():
        copy_txt = out_dir / "COPY.txt"
    add("copy_optional", copy_txt is not None, str(copy_txt) if copy_txt else "run: dup-content copy")

    hard_fail = [c for c in checks if c["name"] in {"mp4", "mp4_size", "pack", "gate_allow"} and not c["ok"]]
    ready = len(hard_fail) == 0

    from content_engine.publish_preflight import publish_next, publish_preflight
    from content_engine.publish_status import publish_status

    pubs = publish_status()
    pre = publish_preflight(live=True, probe=False)
    nxt = publish_next(probe=False)  # soft countdown — no TikTok network hit
    soft_pre = {
        "ok": pre.get("ok"),
        "refuse_live": pre.get("refuse_live"),
        "checks": pre.get("checks"),
        "limits": pre.get("limits"),
        "stats": pre.get("stats"),
    }
    soft_next = {
        "live_allowed_now": nxt.get("live_allowed_now"),
        "hours_remaining": nxt.get("hours_remaining"),
        "ready_at_utc": nxt.get("ready_at_utc"),
        "next_cmd": nxt.get("next_cmd"),
    }
    # Soft check — does not flip ready=false
    add(
        "publish_preflight_soft",
        bool(pre.get("ok")),
        (
            "live inbox allowed"
            if pre.get("ok")
            else str(pre.get("fix_hint") or "wait min_gap / cap")
        ),
    )
    add(
        "publish_next_soft",
        bool(nxt.get("live_allowed_now")),
        (
            "live ok now"
            if nxt.get("live_allowed_now")
            else f"wait {nxt.get('hours_remaining')}h until {nxt.get('ready_at_utc')}"
        ),
    )

    media_qa_soft: dict[str, Any] | None = None
    if mp4 and mp4.is_file() and mp4.stat().st_size > 250_000:
        try:
            from content_engine.media_qa import run_media_qa

            qa = run_media_qa(mp4)
            media_qa_soft = {
                "ok_soft": qa.get("ok"),
                "warnings": qa.get("warnings") or [],
                "silence_events": qa.get("silence_events"),
                "black_events": qa.get("black_events"),
                "freeze_events": qa.get("freeze_events"),
                "lufs_integrated": (qa.get("loudness") or {}).get("lufs_integrated"),
            }
            add(
                "media_qa_soft",
                bool(qa.get("ok")),
                (
                    "structural OK"
                    if qa.get("ok")
                    else f"soft warns={len(qa.get('warnings') or [])}"
                ),
            )
        except Exception as exc:  # noqa: BLE001
            media_qa_soft = {"ok_soft": None, "error": type(exc).__name__}
            add("media_qa_soft", True, f"skipped:{type(exc).__name__}")

    next_steps: list[str] = []
    if not ready:
        next_steps.append("Fix failed hard checks (mp4 / pack / ALLOW) before shipping.")
    else:
        next_steps.append("Local ship: python -m content_engine finish <mp4> --pack <pack>")
        if media_qa_soft and media_qa_soft.get("ok_soft") is False:
            next_steps.append(
                "Soft Media QA flags — inspect: python -m content_engine media-qa <mp4>"
            )
        if pubs["tiktok"]["ready"] and mp4 and pack_path:
            next_steps.append("TikTok: python -m content_engine publish inbox")
            if nxt.get("live_allowed_now"):
                next_steps.append(
                    "TikTok live inbox: python -m content_engine publish inbox --live"
                )
            else:
                next_steps.append(
                    f"TikTok live wait {nxt.get('hours_remaining')}h — "
                    "python -m content_engine publish next"
                )
        elif not pubs["tiktok"]["ready"]:
            next_steps.append("TikTok keys missing — publish status / oauth helper")
        if not pubs["youtube"]["ready"]:
            next_steps.append(
                "YouTube optional: client_secrets.json + token.json "
                "(python -m content_engine publish status)"
            )
        if not pubs["instagram"]["ready"]:
            next_steps.append(
                "Instagram optional: IG_USER_ID + IG_ACCESS_TOKEN "
                "(HTTPS video_url required for live)"
            )

    return {
        "ok": ready,
        "ready": ready,
        "honesty": "ready = local ALLOW artifacts present — not a growth or publish claim.",
        "checks": checks,
        "media_qa_soft": media_qa_soft,
        "publish": {
            "tiktok_ready": pubs["tiktok"]["ready"],
            "youtube_ready": pubs["youtube"]["ready"],
            "instagram_ready": pubs["instagram"]["ready"],
            "preflight": soft_pre,
            "next": soft_next,
        },
        "next": next_steps[0] if len(next_steps) == 1 else next_steps,
        "mp4": str(mp4) if mp4 else None,
        "pack": str(pack_path) if pack_path else None,
    }
