"""Probe TikTok access token via creator_info — no video upload."""

from __future__ import annotations

import os
from typing import Any

from content_engine.env_file import load_dotenv
from content_engine.tiktok_auth import ensure_access_token, refresh_access_token

CREATOR_INFO_URL = "https://open.tiktokapis.com/v2/post/publish/creator_info/query/"
USER_INFO_URL = "https://open.tiktokapis.com/v2/user/info/"


def probe_tiktok(*, refresh_on_fail: bool = True) -> dict[str, Any]:
    """
    Official creator_info query — proves token + Content Posting scope without uploading.
    Also tries user.info.basic so we can tell «token dead» vs «wrong scopes».
    Never returns full access_token.
    """
    load_dotenv()
    ensured = ensure_access_token()
    token = ensured.get("access_token") if ensured.get("ok") else os.environ.get("TIKTOK_ACCESS_TOKEN")
    meta: dict[str, Any] = {
        "schema": "dup.content_tiktok_probe.v1",
        "token_present": bool(token),
        "token_refreshed": bool(ensured.get("refreshed")),
        "honesty": (
            "DUP default = inbox draft (входящие), not feed/лента. "
            "creator_info proves Content Posting product; scope_not_authorized on "
            "creator_info can still leave inbox init workable if video.upload is granted — "
            "check refresh scopes. Not CapCut / not views."
        ),
        "product_path": "inbox",
    }
    if not token:
        return {
            "ok": False,
            "error": "TIKTOK_ACCESS_TOKEN missing (refresh failed)",
            "ensure": {k: ensured.get(k) for k in ensured if k != "access_token"},
            **meta,
        }

    try:
        import httpx
    except ImportError:
        return {"ok": False, "error": "httpx required", **meta}

    try:
        with httpx.Client(timeout=30.0) as client:

            def _creator(tok: str):
                return client.post(
                    CREATOR_INFO_URL,
                    headers={
                        "Authorization": f"Bearer {tok}",
                        "Content-Type": "application/json; charset=UTF-8",
                    },
                    json={},
                )

            def _user(tok: str):
                return client.get(
                    USER_INFO_URL,
                    params={"fields": "open_id,display_name,avatar_url"},
                    headers={"Authorization": f"Bearer {tok}"},
                )

            resp = _creator(str(token))
            if resp.status_code in {401, 403} and refresh_on_fail:
                refreshed = refresh_access_token(persist=True)
                meta["refresh_attempt"] = {
                    k: refreshed.get(k)
                    for k in (
                        "ok",
                        "error",
                        "expires_in",
                        "refresh_rotated",
                        "persisted_to",
                        "scope",
                        "scopes",
                        "has_video_upload",
                        "has_video_publish",
                    )
                    if k in refreshed or refreshed.get("ok") is not None
                }
                if refreshed.get("ok"):
                    token = os.environ.get("TIKTOK_ACCESS_TOKEN") or token
                    meta["token_refreshed"] = True
                    resp = _creator(str(token))

            user_resp = _user(str(token))
            user_payload = user_resp.json() if user_resp.content else {}
            user_err = str(((user_payload.get("error") or {}).get("code") or ""))
            user_data = user_payload.get("data") or {}
            user_info = (user_data.get("user") or user_data) if isinstance(user_data, dict) else {}
            meta["user_info_basic_ok"] = user_resp.status_code < 400 and user_err in {
                "ok",
                "",
            }
            if meta["user_info_basic_ok"] and isinstance(user_info, dict):
                meta["display_name"] = user_info.get("display_name")

            payload = resp.json() if resp.content else {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc), **meta}

    err = payload.get("error") or {}
    err_code = str(err.get("code") or "")
    data = payload.get("data") or {}
    if resp.status_code >= 400 or (err_code and err_code not in {"ok", ""}):
        hint = None
        # Prefer scopes from refresh_attempt already done (never refresh twice)
        ra = meta.get("refresh_attempt") or {}
        if ra.get("scopes") is not None:
            meta["scopes"] = ra.get("scopes")
            meta["has_video_upload"] = ra.get("has_video_upload")
            meta["has_video_publish"] = ra.get("has_video_publish")

        inbox_ok = bool(meta.get("has_video_upload"))
        if err_code == "scope_not_authorized" and inbox_ok:
            # DUP product path = inbox. creator_info can 401 while video.upload is granted.
            return {
                "ok": True,
                "inbox_ready": True,
                "creator_info_ok": False,
                "http_status": resp.status_code,
                "error_code": err_code,
                "error_message": str(err.get("message") or "")[:300],
                "note": (
                    "creator_info refused, but scope video.upload is present — "
                    "inbox/входящие path OK; feed/direct needs video.publish (absent)."
                ),
                "fix_hint": (
                    "Use --mode inbox only. Skip --mode direct until video.publish + audit."
                ),
                **meta,
            }

        if err_code == "scope_not_authorized":
            hint = (
                "No video.upload on token. Re-OAuth: scripts/tiktok_oauth_helper.py "
                "(scopes user.info.basic,video.upload). Enable Content Posting API. "
                "Do not use --mode direct."
            )
        else:
            hint = None
        return {
            "ok": False,
            "inbox_ready": False,
            "creator_info_ok": False,
            "http_status": resp.status_code,
            "error_code": err_code or f"http_{resp.status_code}",
            "error_message": str(err.get("message") or "")[:300],
            "fix_hint": hint,
            "raw_snip": (resp.text or "")[:400],
            **meta,
        }

    # Safe subset — no tokens
    safe = {
        "creator_username": data.get("creator_username"),
        "creator_nickname": data.get("creator_nickname"),
        "privacy_level_options": data.get("privacy_level_options"),
        "comment_disabled": data.get("comment_disabled"),
        "duet_disabled": data.get("duet_disabled"),
        "stitch_disabled": data.get("stitch_disabled"),
        "max_video_post_duration_sec": data.get("max_video_post_duration_sec"),
    }
    return {
        "ok": True,
        "inbox_ready": True,
        "creator_info_ok": True,
        "http_status": resp.status_code,
        "creator": {k: v for k, v in safe.items() if v is not None},
        **meta,
    }
