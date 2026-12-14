"""Publish readiness — presence only, never secret values."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from content_engine.env_file import load_dotenv
from content_engine.pipeline import PACKAGE_ROOT


def publish_status(*, probe_tiktok: bool = False) -> dict[str, Any]:
    """Report which official publish paths have credentials attached (booleans only)."""
    load_dotenv()
    from content_engine import tiktok_credstore as cs

    cred_names: list[str] = []
    if cs.available():
        for name in cs.TIKTOK_KEY_NAMES:
            try:
                if cs.get_secret(name):
                    cred_names.append(name)
            except cs.CredStoreError:
                pass

    credentials_present = bool(
        os.environ.get("TIKTOK_ACCESS_TOKEN")
        or (
            os.environ.get("TIKTOK_REFRESH_TOKEN")
            and os.environ.get("TIKTOK_CLIENT_KEY")
            and os.environ.get("TIKTOK_CLIENT_SECRET")
        )
    )
    tiktok: dict[str, Any] = {
        "credentials_present": credentials_present,
        # ready ≈ credentials; content_posting_ok only after successful probe
        "ready": credentials_present,
        "content_posting_ok": None,
        "access_token": bool(os.environ.get("TIKTOK_ACCESS_TOKEN")),
        "refresh_token": bool(os.environ.get("TIKTOK_REFRESH_TOKEN")),
        "client_key": bool(os.environ.get("TIKTOK_CLIENT_KEY")),
        "client_secret": bool(os.environ.get("TIKTOK_CLIENT_SECRET")),
        "privacy_level_set": bool(os.environ.get("TIKTOK_PRIVACY_LEVEL")),
        "credstore": {
            "available": cs.available(),
            "names_present": cred_names,
        },
        "cli": "python -m content_engine tiktok <mp4> --pack <pack> --mode inbox --dry-run",
        "note": (
            "credentials_present ≠ Content Posting scope. "
            "Run: publish probe. Official API only — no cookie bots."
        ),
    }
    if probe_tiktok:
        from content_engine.tiktok_probe import probe_tiktok as _probe

        tiktok["probe"] = _probe()
        probe = tiktok["probe"]
        tiktok["content_posting_ok"] = bool(probe.get("ok"))
        tiktok["probe_ok"] = tiktok["content_posting_ok"]
        tiktok["inbox_ready"] = bool(probe.get("inbox_ready") or probe.get("ok"))
        tiktok["has_video_upload"] = probe.get("has_video_upload")
        tiktok["has_video_publish"] = probe.get("has_video_publish")
        tiktok["ready_for_inbox_upload"] = tiktok["inbox_ready"]
        tiktok["ready_for_feed"] = bool(probe.get("has_video_publish"))
        if not tiktok["inbox_ready"]:
            tiktok["block"] = probe.get("error_code") or probe.get("error")
            tiktok["fix_hint"] = probe.get("fix_hint")
        elif not probe.get("creator_info_ok", True):
            tiktok["note_extra"] = (
                "inbox OK via video.upload; creator_info soft-fail — still not feed"
            )

    yt_secrets = Path(
        os.environ.get("YOUTUBE_CLIENT_SECRETS")
        or str(PACKAGE_ROOT / "client_secrets.json")
    )
    yt_token = Path(os.environ.get("YOUTUBE_TOKEN") or str(PACKAGE_ROOT / "token.json"))
    yt_secrets_ok = yt_secrets.is_file()
    yt_token_ok = yt_token.is_file()
    yt_missing: list[str] = []
    if not yt_secrets_ok:
        yt_missing.append("client_secrets.json")
    if not yt_token_ok:
        yt_missing.append("token.json")
    youtube = {
        "credentials_present": yt_secrets_ok and yt_token_ok,
        "ready": yt_secrets_ok and yt_token_ok,
        "client_secrets": yt_secrets_ok,
        "token": yt_token_ok,
        "missing": yt_missing,
        "cli": "python -m content_engine youtube <mp4> --pack <pack> --dry-run",
        "cli_live": "python -m content_engine youtube <mp4> --pack <pack> --privacy private",
        "note": (
            "YouTube Data API official OAuth only. ready = files on disk — "
            "not a channel quota probe. Default privacy=private."
        ),
        "optional": True,
    }

    ig_uid = bool(os.environ.get("IG_USER_ID"))
    ig_tok = bool(os.environ.get("IG_ACCESS_TOKEN"))
    ig_missing: list[str] = []
    if not ig_uid:
        ig_missing.append("IG_USER_ID")
    if not ig_tok:
        ig_missing.append("IG_ACCESS_TOKEN")
    instagram = {
        "credentials_present": ig_uid and ig_tok,
        "ready": ig_uid and ig_tok,
        "user_id": ig_uid,
        "access_token": ig_tok,
        "missing": ig_missing,
        "cli": "python -m content_engine instagram <mp4> --pack <pack> --dry-run",
        "cli_live": (
            "python -m content_engine instagram <mp4> --pack <pack> "
            "--video-url https://…/v.mp4"
        ),
        "note": (
            "Instagram Graph Reels — official only. Live requires public HTTPS "
            "video_url (local path refused). ready = env flags — not a Graph probe."
        ),
        "optional": True,
        "requires_https_video_url": True,
    }

    return {
        "schema": "dup.content_publish_status.v1",
        "ok": True,
        "tiktok": tiktok,
        "youtube": youtube,
        "instagram": instagram,
        "any_ready": bool(tiktok["ready"] or youtube["ready"] or instagram["ready"]),
        "product_path": "tiktok_inbox",
        "optional_platforms": ["youtube", "instagram"],
        "honesty": (
            "Presence flags only — no token values. ready ≠ posted. "
            "TikTok product path = inbox/входящие. YT/IG optional. "
            "Always --dry-run before live upload. ALLOW pack still required."
        ),
    }
