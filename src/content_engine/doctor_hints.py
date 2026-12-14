"""Concrete fix hints for doctor / CLI (no autofix)."""

from __future__ import annotations

from typing import Any


def doctor_with_hints(info: dict[str, Any]) -> dict[str, Any]:
    hints: list[str] = []
    if not info.get("ffmpeg"):
        hints.append(
            "ffmpeg missing — install FFmpeg on PATH or rely on imageio-ffmpeg "
            "(pip install imageio-ffmpeg); then re-run: python -m content_engine doctor"
        )
    if not info.get("font"):
        hints.append(
            "font missing for burned captions — install a TTF (DejaVu/Arial) or set "
            "brand captions font path in configs/brand.toml"
        )
    pol = info.get("pollinations") or {}
    if isinstance(pol, dict) and pol.get("ok") is False:
        hints.append(
            "Pollinations unreachable — use visuals.provider=synthetic or add local "
            "assets/ + offline run; or retry later (IP rate limits)"
        )
    man = info.get("manim") or {}
    if isinstance(man, dict) and not man.get("available"):
        hints.append(
            "Manim not installed — only needed for visual_type=manim scenes: "
            "pip install 'dup-content-engine[manim]'"
        )
    if info.get("tts_provider") == "offline":
        hints.append(
            "TTS offline — for spoken voice omit --offline-tts (edge-tts) or set "
            "ELEVENLABS_API_KEY / Azure keys in env"
        )
    wh = info.get("whisper") or {}
    if isinstance(wh, dict) and not wh.get("available"):
        hints.append(
            "faster-whisper missing — needed for captions-asr / run --align-captions "
            "(audio_verified): pip install 'dup-content-engine[whisper]'"
        )
    else:
        hints.append(
            "Forced-align: python -m content_engine run script.json --align-captions "
            "(Edge↔Whisper → audio_verified only when drift OK)"
        )
    assets = info.get("assets")
    if assets:
        hints.append(
            f"Put local b-roll under {assets} (mp4/jpg) for better visuals before "
            "stock/pollinations"
        )
    hints.append(
        "First video: python -m content_engine quickstart --offline-tts"
    )
    pubs = info.get("publish") or {}
    if isinstance(pubs, dict):
        if pubs.get("tiktok_ready"):
            hints.append(
                "TikTok credentials present — verify scope: "
                "python -m content_engine publish probe "
                "(scope_not_authorized → re-OAuth + enable Content Posting API)"
            )
            hints.append(
                "Countdown / gap: python -m content_engine publish next "
                "(then publish inbox dry-run; --live only when allowed + explicit)"
            )
            hints.append(
                "After upload: python -m content_engine publish last | publish fetch"
            )
        else:
            hints.append(
                "TikTok not ready — Credential Manager / OAuth: "
                "scripts/tiktok_oauth_helper.py then publish probe"
            )
        if not pubs.get("youtube_ready"):
            hints.append(
                "YouTube optional — missing client_secrets.json and/or token.json; "
                "dry-run still works for pack check: "
                "python -m content_engine youtube <mp4> --pack <pack> --dry-run"
            )
        else:
            hints.append(
                "YouTube credentials present — "
                "python -m content_engine youtube <mp4> --pack <pack> --dry-run "
                "then privacy=private live (not growth claim)"
            )
        if not pubs.get("instagram_ready"):
            hints.append(
                "Instagram optional — set IG_USER_ID + IG_ACCESS_TOKEN; "
                "live needs public HTTPS video_url (local path refused)"
            )
        else:
            hints.append(
                "Instagram credentials present — still need HTTPS video_url for live Reels"
            )
        hints.append(
            "Local templates (not CapCut cloud): python -m content_engine templates "
            "— refuse CapCut marketplace download / donor project import"
        )
        hints.append(
            "Local looks (ffmpeg eq, not CapCut LUTs): "
            "python -m content_engine looks "
            "or looks --apply video.mp4 --preset cinematic"
        )
    hints.append(
        "Structural Media QA (soft): python -m content_engine media-qa <mp4> "
        "— silence/black/freeze/LUFS; not taste/virality"
    )
    hints.append(
        "Ops UI (RU/EN/ES/PT/DE): python -m content_engine serve   # alias of console"
    )
    out = dict(info)
    out["fix_hints"] = hints
    return out
