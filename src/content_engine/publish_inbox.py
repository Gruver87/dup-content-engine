"""One-shot: latest ALLOW pack → TikTok inbox (explicit; default dry_run for safety in helpers)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from content_engine.copydesk import copy_from_paths
from content_engine.pipeline import PACKAGE_ROOT
from content_engine.tiktok_publish import tiktok_publish


def _pack_allowed(pack: dict[str, Any]) -> bool:
    gate = pack.get("gate") or {}
    return bool(
        (isinstance(gate, dict) and (gate.get("allowed") is True or gate.get("detail") == "ALLOW"))
        or pack.get("allowed") is True
    )


def find_latest_allow(
    search_roots: list[Path] | None = None,
) -> dict[str, Any]:
    roots = search_roots or [
        PACKAGE_ROOT / "out" / "quickstart",
        PACKAGE_ROOT / "out" / "demo",
        PACKAGE_ROOT / "out" / "runs",
        PACKAGE_ROOT / "out" / "ship",
        PACKAGE_ROOT / "out",
    ]
    packs: list[Path] = []
    for root in roots:
        if not root.is_dir():
            continue
        packs.extend(root.glob("verified_pack_*.json"))
        packs.extend(root.glob("**/verified_pack_*.json"))
    # newest first
    seen: set[str] = set()
    uniq: list[Path] = []
    for p in sorted(packs, key=lambda x: x.stat().st_mtime, reverse=True):
        k = str(p.resolve())
        if k in seen:
            continue
        seen.add(k)
        uniq.append(p)

    for pack_path in uniq:
        try:
            pack = json.loads(pack_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not _pack_allowed(pack):
            continue
        mp4 = Path(str(pack.get("output_mp4") or pack.get("mp4") or ""))
        if not mp4.is_file():
            rid = pack_path.name.replace("verified_pack_", "").replace(".json", "")
            cand = pack_path.parent / f"{rid}.mp4"
            if cand.is_file():
                mp4 = cand
        if not mp4.is_file():
            continue
        return {
            "ok": True,
            "mp4": mp4,
            "pack_path": pack_path,
            "pack": pack,
            "title": pack.get("title"),
        }
    return {"ok": False, "error": "no ALLOW verified_pack + mp4 under out/"}


def caption_for_pack(pack_path: Path, *, caption: str = "") -> str:
    if (caption or "").strip():
        return caption.strip()[:2200]
    copy = copy_from_paths(pack_path=pack_path)
    if copy.get("ok"):
        plat = (copy.get("platforms") or {}).get("tiktok") or {}
        return str(plat.get("caption") or copy.get("caption") or "")[:2200]
    return ""


def publish_latest_inbox(
    *,
    dry_run: bool = True,
    caption: str = "",
    search_roots: list[Path] | None = None,
    skip_preflight: bool = False,
) -> dict[str, Any]:
    from content_engine.publish_evidence import ensure_publish_readme
    from content_engine.publish_preflight import publish_preflight

    ensure_publish_readme()
    found = find_latest_allow(search_roots)
    if not found.get("ok"):
        return found

    pre = None
    if not skip_preflight:
        pre = publish_preflight(live=not dry_run, probe=True)
        if not dry_run and pre.get("refuse_live"):
            return {
                "ok": False,
                "error": "preflight_refuse_live",
                "preflight": pre,
                "selected": {
                    "mp4": str(found["mp4"]),
                    "pack": str(found["pack_path"]),
                    "title": found.get("title"),
                },
                "product_path": "inbox",
                "honesty": "Live inbox blocked by daily_cap / min_gap / inbox_ready",
            }

    mp4: Path = found["mp4"]
    pack_path: Path = found["pack_path"]
    cap = caption_for_pack(pack_path, caption=caption)
    result = tiktok_publish(
        mp4,
        pack_path=pack_path,
        mode="inbox",
        dry_run=dry_run,
        caption=cap,
        audit_path=PACKAGE_ROOT / "audit.jsonl",
    )
    result["selected"] = {
        "mp4": str(mp4),
        "pack": str(pack_path),
        "title": found.get("title"),
        "caption_len": len(cap),
    }
    result["product_path"] = "inbox"
    if pre is not None:
        result["preflight"] = {
            "ok": pre.get("ok"),
            "checks": pre.get("checks"),
            "limits": pre.get("limits"),
            "stats": pre.get("stats"),
        }
    if dry_run:
        try:
            from content_engine.publish_evidence import record_publish

            # Dry-run also leaves a breadcrumb (dry_run=true) for console
            result["evidence"] = record_publish(result)
        except Exception:  # noqa: BLE001
            pass
    return result
