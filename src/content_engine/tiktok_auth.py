"""Official TikTok OAuth token refresh — writes rotated tokens back to .env."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from content_engine.env_file import load_dotenv
from content_engine.pipeline import PACKAGE_ROOT
from content_engine.tiktok_credstore import persist_tokens

TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
ENV_PATH = PACKAGE_ROOT / ".env"


def refresh_access_token(
    *,
    env_path: Path | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """
    Exchange TIKTOK_REFRESH_TOKEN for a new access_token (official API).
    Requires TIKTOK_CLIENT_KEY + TIKTOK_CLIENT_SECRET in env/.env.
    """
    load_dotenv(override=False)
    dest = env_path or ENV_PATH
    client_key = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
    client_secret = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
    refresh = os.environ.get("TIKTOK_REFRESH_TOKEN", "").strip()
    missing = [
        k
        for k, v in (
            ("TIKTOK_CLIENT_KEY", client_key),
            ("TIKTOK_CLIENT_SECRET", client_secret),
            ("TIKTOK_REFRESH_TOKEN", refresh),
        )
        if not v
    ]
    if missing:
        return {
            "ok": False,
            "error": f"missing env: {', '.join(missing)}",
            "missing_env": missing,
            "hint": "Re-run scripts/tiktok_oauth_helper.py (saves refresh + optional client creds).",
        }

    try:
        import httpx
    except ImportError:
        return {"ok": False, "error": "httpx required"}

    try:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(
                TOKEN_URL,
                data={
                    "client_key": client_key,
                    "client_secret": client_secret,
                    "grant_type": "refresh_token",
                    "refresh_token": refresh,
                },
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Cache-Control": "no-cache",
                },
            )
            payload = r.json()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}

    body = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    token = body.get("access_token") if isinstance(body, dict) else None
    if not token:
        return {
            "ok": False,
            "error": payload.get("error") or payload.get("message") or payload,
            "error_description": payload.get("error_description"),
            "http_status": r.status_code,
        }

    new_refresh = body.get("refresh_token") or refresh
    expires_in = body.get("expires_in")
    # Scope string from TikTok (e.g. "user.info.basic,video.upload") — never a secret
    scope_raw = body.get("scope") if isinstance(body, dict) else None
    scopes = []
    if isinstance(scope_raw, str) and scope_raw.strip():
        scopes = [s.strip() for s in scope_raw.replace(" ", "").split(",") if s.strip()]
    persisted_to: list[str] = []
    if persist:
        # TikTok rotates the refresh token on every refresh: write it to the single shared store,
        # never to a second copy that would be left with a dead token.
        persisted_to = persist_tokens(
            {"TIKTOK_ACCESS_TOKEN": str(token), "TIKTOK_REFRESH_TOKEN": str(new_refresh)},
            env_path=dest,
        )

    last4 = str(token)[-4:] if len(str(token)) >= 4 else "****"
    return {
        "ok": True,
        "access_token_len": len(str(token)),
        "access_token_last4": last4,
        "expires_in": expires_in,
        "scope": scope_raw,
        "scopes": scopes,
        "has_video_upload": "video.upload" in scopes,
        "has_video_publish": "video.publish" in scopes,
        "refresh_rotated": str(new_refresh) != refresh,
        "persisted": persist,
        "persisted_to": persisted_to,
        "env": str(dest),
        "note": (
            "Official refresh only — not a cookie/session bot. "
            "Inbox draft needs video.upload; feed/direct needs video.publish + app audit."
        ),
    }


def ensure_access_token() -> dict[str, Any]:
    """Return a usable access token; refresh if missing or after failed probe."""
    load_dotenv()
    token = os.environ.get("TIKTOK_ACCESS_TOKEN", "").strip()
    if token:
        return {"ok": True, "access_token": token, "refreshed": False}
    refreshed = refresh_access_token(persist=True)
    if not refreshed.get("ok"):
        return refreshed
    token = os.environ.get("TIKTOK_ACCESS_TOKEN", "").strip()
    if not token:
        return {"ok": False, "error": "refresh ok but token still empty"}
    return {"ok": True, "access_token": token, "refreshed": True}
