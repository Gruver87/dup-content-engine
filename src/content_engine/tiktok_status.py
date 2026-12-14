"""Poll TikTok Content Posting status by publish_id (no re-upload)."""

from __future__ import annotations

import os
from typing import Any

from content_engine.env_file import load_dotenv
from content_engine.tiktok_auth import ensure_access_token, refresh_access_token

STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"


def fetch_publish_status(publish_id: str, *, refresh_on_fail: bool = True) -> dict[str, Any]:
    """Official status/fetch — processing state for inbox/direct uploads."""
    pid = (publish_id or "").strip()
    meta: dict[str, Any] = {
        "schema": "dup.content_tiktok_status.v1",
        "publish_id": pid,
        "honesty": (
            "Status poll only — not views/virality. "
            "inbox drafts finish caption in the TikTok app."
        ),
    }
    if not pid:
        return {"ok": False, "error": "publish_id required", **meta}

    load_dotenv()
    ensured = ensure_access_token()
    token = ensured.get("access_token") if ensured.get("ok") else os.environ.get(
        "TIKTOK_ACCESS_TOKEN"
    )
    if not token:
        return {"ok": False, "error": "TIKTOK_ACCESS_TOKEN missing", **meta}

    try:
        import httpx
    except ImportError:
        return {"ok": False, "error": "httpx required", **meta}

    try:
        with httpx.Client(timeout=30.0) as client:

            def _call(tok: str):
                return client.post(
                    STATUS_URL,
                    headers={
                        "Authorization": f"Bearer {tok}",
                        "Content-Type": "application/json; charset=UTF-8",
                    },
                    json={"publish_id": pid},
                )

            resp = _call(str(token))
            if resp.status_code in {401, 403} and refresh_on_fail:
                refreshed = refresh_access_token(persist=True)
                meta["token_refreshed"] = bool(refreshed.get("ok"))
                if refreshed.get("ok"):
                    token = os.environ.get("TIKTOK_ACCESS_TOKEN") or token
                    resp = _call(str(token))
            payload = resp.json() if resp.content else {}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc), **meta}

    err = payload.get("error") or {}
    err_code = str(err.get("code") or "")
    data = payload.get("data") or {}
    if resp.status_code >= 400 or (err_code and err_code not in {"ok", ""}):
        return {
            "ok": False,
            "http_status": resp.status_code,
            "error_code": err_code or f"http_{resp.status_code}",
            "error_message": str(err.get("message") or "")[:300],
            "raw_snip": (resp.text or "")[:400],
            **meta,
        }

    status = data.get("status")
    return {
        "ok": True,
        "http_status": resp.status_code,
        "status": status,
        "fail_reason": data.get("fail_reason"),
        "publicaly_available_post_id": data.get("publicaly_available_post_id"),
        "uploaded_bytes": data.get("uploaded_bytes"),
        "data": {
            k: data.get(k)
            for k in (
                "status",
                "fail_reason",
                "publicaly_available_post_id",
                "uploaded_bytes",
            )
            if data.get(k) is not None
        },
        **meta,
    }
