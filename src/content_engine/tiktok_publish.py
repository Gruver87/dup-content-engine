"""TikTok Content Posting API (official) — inbox draft first; no cookie bots."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


API = "https://open.tiktokapis.com"


def _load_pack(pack_path: Path | None) -> dict[str, Any] | None:
    if not pack_path or not pack_path.is_file():
        return None
    try:
        return json.loads(pack_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def tiktok_publish(
    mp4: Path,
    *,
    pack_path: Path | None = None,
    mode: str = "inbox",
    dry_run: bool = False,
    audit_path: Path | None = None,
    caption: str = "",
) -> dict[str, Any]:
    """
    Official TikTok upload.

    mode=inbox  → /v2/post/publish/inbox/video/init/ (scope video.upload) — draft in app
    mode=direct → /v2/post/publish/video/init/ (scope video.publish) — needs app audit

    Refuse cookie bots / session stealers. Unaudited direct posts stay private on TikTok's side.
    """
    if not mp4.is_file():
        return {"ok": False, "error": f"mp4 missing: {mp4}"}

    pack = _load_pack(pack_path)
    if pack_path and pack is None:
        return {"ok": False, "error": "pack unreadable — refuse"}
    if pack is not None and not (pack.get("gate") or {}).get("allowed"):
        return {"ok": False, "error": "pack gate not ALLOW — refuse"}

    mode = (mode or "inbox").lower()
    if mode not in {"inbox", "direct"}:
        return {"ok": False, "error": "mode must be inbox|direct"}

    # Soft caption from COPY/pack when caller left it empty (still inbox — caption finished in app)
    cap = (caption or "").strip()
    if not cap and pack_path is not None:
        try:
            from content_engine.publish_inbox import caption_for_pack

            cap = caption_for_pack(pack_path, caption="")
        except Exception:  # noqa: BLE001
            cap = ""

    from content_engine.env_file import load_dotenv
    from content_engine.tiktok_auth import ensure_access_token, refresh_access_token

    load_dotenv()
    ensured = ensure_access_token()
    token = ensured.get("access_token") if ensured.get("ok") else os.environ.get("TIKTOK_ACCESS_TOKEN")
    meta = {
        "platform": "tiktok",
        "mode": mode,
        "mp4": str(mp4),
        "bytes": mp4.stat().st_size,
        "caption": cap[:2200],
        "token_refreshed": bool(ensured.get("refreshed")),
        "note": (
            "Official Content Posting API only. "
            "DUP default mode=inbox → draft/входящие in creator app (not feed/лента). "
            "direct → feed attempt needs video.publish + TikTok app audit. "
            "No Playwright/cookie bots."
        ),
        "product_path": "inbox" if mode == "inbox" else "direct_feed_attempt",
    }

    if dry_run:
        missing = []
        if not token:
            missing.append("TIKTOK_ACCESS_TOKEN")
            if not os.environ.get("TIKTOK_REFRESH_TOKEN"):
                missing.append("TIKTOK_REFRESH_TOKEN")
        return {
            "ok": True,
            "dry_run": True,
            **meta,
            "env_ready": bool(token),
            "missing_env": missing,
            "message": "dry_run OK — no TikTok API call",
        }

    if not token:
        return {
            "ok": False,
            "error": (
                "TIKTOK_ACCESS_TOKEN missing (and refresh failed). "
                "Run scripts/tiktok_oauth_helper.py or: dup-content tiktok-refresh. "
                "Or: dup-content export … for manual upload."
            ),
            "refresh": ensured if not ensured.get("ok") else None,
            **meta,
        }

    if mode == "direct":
        # Honest warning path — still attempt only if user asked
        meta["audit_warning"] = (
            "Unaudited clients: TikTok may force private visibility until app audit passes."
        )

    try:
        import httpx
    except ImportError:
        return {"ok": False, "error": "httpx required", **meta}

    size = mp4.stat().st_size
    # Single-chunk upload for typical Shorts (<64MB); chunk if larger
    chunk_size = size if size <= 64 * 1024 * 1024 else 10 * 1024 * 1024
    # TikTok rule: total_chunk_count = floor(video_size / chunk_size); the last
    # chunk absorbs the remainder (allowed up to 128 MB). ceil() is rejected
    # with "The total chunk count is invalid".
    total_chunks = max(1, size // chunk_size)

    if mode == "inbox":
        init_url = f"{API}/v2/post/publish/inbox/video/init/"
        body: dict[str, Any] = {
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": size,
                "chunk_size": chunk_size,
                "total_chunk_count": total_chunks,
            }
        }
    else:
        init_url = f"{API}/v2/post/publish/video/init/"
        body = {
            "post_info": {
                "title": (cap or (pack.get("title") if pack else None) or "DUP Short")[:150],
                "privacy_level": os.environ.get("TIKTOK_PRIVACY_LEVEL", "SELF_ONLY"),
                "disable_duet": False,
                "disable_comment": False,
                "disable_stitch": False,
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": size,
                "chunk_size": chunk_size,
                "total_chunk_count": total_chunks,
            },
        }

    def _auth_headers(tok: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {tok}",
            "Content-Type": "application/json; charset=UTF-8",
        }

    def _needs_refresh(resp: Any) -> bool:
        if getattr(resp, "status_code", 0) in {401, 403}:
            return True
        try:
            err = ((resp.json() or {}).get("error") or {})
            code = str(err.get("code") or "")
            return code in {"access_token_invalid", "scope_not_authorized"}
        except Exception:  # noqa: BLE001
            return "access_token" in (getattr(resp, "text", "") or "").lower()

    refresh_attempt: dict[str, Any] | None = None
    try:
        with httpx.Client(timeout=120.0) as client:
            init = client.post(init_url, headers=_auth_headers(str(token)), json=body)
            if init.status_code >= 400 or _needs_refresh(init):
                # One automatic refresh + retry (official refresh_token grant)
                refresh_attempt = refresh_access_token(persist=True)
                if refresh_attempt.get("ok"):
                    token = os.environ.get("TIKTOK_ACCESS_TOKEN") or token
                    meta["token_refreshed"] = True
                    init = client.post(init_url, headers=_auth_headers(str(token)), json=body)
                if init.status_code >= 400 or _needs_refresh(init):
                    return {
                        "ok": False,
                        "error": f"init failed: {init.text[:600]}",
                        "refresh_attempt": refresh_attempt,
                        **meta,
                    }
            init_json = init.json() or {}
            err_code = str(((init_json.get("error") or {}).get("code") or "ok"))
            if err_code not in {"ok", ""}:
                return {
                    "ok": False,
                    "error": f"init error: {err_code} {init.text[:500]}",
                    **meta,
                }
            data = init_json.get("data") or {}
            upload_url = data.get("upload_url")
            publish_id = data.get("publish_id")
            if not upload_url:
                return {"ok": False, "error": f"no upload_url: {init.text[:400]}", **meta}

            # Chunked PUT
            with mp4.open("rb") as f:
                for i in range(total_chunks):
                    start = i * chunk_size
                    is_last = i == total_chunks - 1
                    chunk = f.read(size - start if is_last else chunk_size)
                    end = start + len(chunk) - 1
                    if not chunk or (is_last and end != size - 1):
                        return {
                            "ok": False,
                            "error": f"local read mismatch on chunk {i}: expected end {size - 1}, got {end}",
                            **meta,
                        }
                    put_headers = {
                        "Content-Type": "video/mp4",
                        "Content-Length": str(len(chunk)),
                        "Content-Range": f"bytes {start}-{end}/{size}",
                    }
                    put = client.put(upload_url, headers=put_headers, content=chunk)
                    if put.status_code not in {200, 201, 206}:
                        return {
                            "ok": False,
                            "error": f"chunk {i} upload failed: {put.status_code} {put.text[:300]}",
                            **meta,
                        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc), **meta}

    result = {
        "ok": True,
        "dry_run": False,
        "publish_id": publish_id,
        **meta,
        "message": (
            "Uploaded to TikTok inbox/draft — finish caption/publish in the app"
            if mode == "inbox"
            else "Direct post submitted — check TikTok for processing/visibility"
        ),
    }
    if audit_path is not None:
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        row = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": "publish_allow",
            "day": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "platform": "tiktok",
            "mode": mode,
            "publish_id": publish_id,
            "mp4": str(mp4),
            "pack": str(pack_path) if pack_path else None,
        }
        with audit_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        result["audit"] = str(audit_path)
    try:
        from content_engine.publish_evidence import record_publish, sync_status_into_last

        result["evidence"] = record_publish(result)
        # One status poll right after live inbox (no feed claim)
        if publish_id:
            try:
                from content_engine.tiktok_status import fetch_publish_status

                st = fetch_publish_status(str(publish_id))
                result["status_poll"] = {
                    k: st.get(k)
                    for k in ("ok", "status", "fail_reason", "http_status", "error_code")
                    if st.get(k) is not None
                }
                if st.get("ok"):
                    result["evidence_status"] = sync_status_into_last(st)
            except Exception as poll_exc:  # noqa: BLE001
                result["status_poll_error"] = type(poll_exc).__name__
    except Exception as exc:  # noqa: BLE001
        result["evidence_error"] = type(exc).__name__
    return result
