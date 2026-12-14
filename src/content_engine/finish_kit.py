"""After ALLOW — write copy + ship bundle locally (no auto-post)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from content_engine.brand import load_brand
from content_engine.bundle import build_bundle
from content_engine.copydesk import copy_from_paths
from content_engine.pipeline import DEFAULT_BRAND, PACKAGE_ROOT
from content_engine.ready_check import check_ready


def finish_allow_run(
    mp4: Path,
    pack_path: Path,
    *,
    script_path: Path | None = None,
    ship_dir: Path | None = None,
    brand_path: Path | None = None,
    loudnorm: bool = False,
) -> dict[str, Any]:
    """Produce COPY + optional loudnorm + bundle + ready checklist."""
    if not mp4.is_file() or not pack_path.is_file():
        return {"ok": False, "error": "mp4/pack missing — refuse finish"}

    out_ship = ship_dir or (PACKAGE_ROOT / "out" / "ship")
    brand = load_brand(brand_path or DEFAULT_BRAND)

    work_mp4 = mp4
    notes: list[str] = []
    if loudnorm:
        from content_engine.loudnorm import normalize_mp4

        ln_out = mp4.with_name(mp4.stem + ".loudnorm.mp4")
        ln = normalize_mp4(mp4, ln_out)
        if ln.get("ok"):
            work_mp4 = Path(str(ln["output"]))
            notes.append("loudnorm")
        else:
            notes.append(f"loudnorm_skip:{ln.get('error')}")

    # Prefer sibling script if not provided
    if script_path is None:
        sib = mp4.with_suffix(".script.json")
        if sib.is_file():
            script_path = sib

    copy_out = out_ship / "_copy" / f"{mp4.stem}_COPY.json"
    copy = copy_from_paths(
        script_path=script_path,
        pack_path=pack_path,
        brand=brand,
        out_path=copy_out,
    )
    # Also drop COPY.txt beside the mp4 so ready_check sees copy_optional
    if copy.get("ok"):
        beside = mp4.parent / "COPY.txt"
        caption = str(
            ((copy.get("platforms") or {}).get("tiktok") or {}).get("caption")
            or copy.get("caption")
            or ""
        )
        beside.write_text(
            f"{copy.get('title') or ''}\n\n{caption}\n\n# {copy.get('honesty') or ''}\n",
            encoding="utf-8",
        )
        notes.append(f"copy_beside={beside}")

    srt = mp4.with_suffix(".srt")
    thumb = Path(str(mp4).replace(".mp4", ".thumb.jpg"))
    bundle = build_bundle(
        work_mp4,
        pack_path=pack_path,
        out_dir=out_ship,
        srt=srt if srt.is_file() else None,
        thumb=thumb if thumb.is_file() else None,
        script_path=script_path,
        copy_json=copy_out if copy.get("ok") else None,
        zip_it=True,
    )
    ready = check_ready(mp4=work_mp4, pack_path=pack_path, out_dir=mp4.parent)
    from content_engine.media_qa import run_media_qa
    from content_engine.publish_preflight import publish_next

    qa_soft: dict[str, Any]
    try:
        qa_raw = run_media_qa(work_mp4)
        qa_soft = {
            "ok_soft": qa_raw.get("ok"),
            "warnings": qa_raw.get("warnings") or [],
            "silence_events": qa_raw.get("silence_events"),
            "black_events": qa_raw.get("black_events"),
            "freeze_events": qa_raw.get("freeze_events"),
            "lufs_integrated": (qa_raw.get("loudness") or {}).get("lufs_integrated"),
            "true_peak_dbtp": (qa_raw.get("loudness") or {}).get("true_peak_dbtp"),
            "honesty": "Soft Media QA — structural probes only; not taste/virality; does not flip finish ok.",
        }
        if qa_soft["warnings"]:
            notes.append(f"media_qa_soft_warn={len(qa_soft['warnings'])}")
    except Exception as exc:  # noqa: BLE001 — soft path never blocks finish
        qa_soft = {
            "ok_soft": None,
            "error": type(exc).__name__,
            "honesty": "Media QA soft skip — finish still local-only.",
        }

    nxt = (ready.get("publish") or {}).get("next") or publish_next(probe=False)
    next_pub: list[str] = []
    if ready.get("ready"):
        next_pub.append(
            "TikTok inbox dry-run: python -m content_engine publish inbox"
        )
        if nxt.get("live_allowed_now"):
            next_pub.append(
                "TikTok inbox live (when you say залей): "
                "python -m content_engine publish inbox --live"
            )
        else:
            next_pub.append(
                f"TikTok live wait {nxt.get('hours_remaining')}h — "
                "python -m content_engine publish next"
            )
        yt = (ready.get("publish") or {}).get("youtube_ready")
        ig = (ready.get("publish") or {}).get("instagram_ready")
        if not yt:
            next_pub.append("YouTube optional — keys missing (publish status)")
        if not ig:
            next_pub.append("Instagram optional — keys missing (HTTPS video_url)")
    # Append publish countdown into beside COPY when present
    if copy.get("ok"):
        beside = mp4.parent / "COPY.txt"
        if beside.is_file():
            beside.write_text(
                beside.read_text(encoding="utf-8")
                + "\n# publish next: "
                + (
                    "live ok"
                    if nxt.get("live_allowed_now")
                    else f"wait {nxt.get('hours_remaining')}h"
                )
                + f"\n# {nxt.get('next_cmd') or ''}\n",
                encoding="utf-8",
            )
    return {
        "ok": bool(bundle.get("ok") and ready.get("ready")),
        "notes": notes,
        "copy": copy,
        "bundle": bundle,
        "ready": ready,
        "media_qa_soft": qa_soft,
        "publish_next": {
            "live_allowed_now": nxt.get("live_allowed_now"),
            "hours_remaining": nxt.get("hours_remaining"),
            "ready_at_utc": nxt.get("ready_at_utc"),
            "next_cmd": nxt.get("next_cmd"),
        },
        "next_publish": next_pub,
        "honesty": "Finish kit is local only — no platform auto-post.",
    }
