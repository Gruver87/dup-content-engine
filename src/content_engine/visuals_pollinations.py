"""Pollinations.ai stills → FFmpeg Ken Burns clips (no API key on Classic endpoint).

Fail-closed: network/empty image / offline → raise VisualGateRefuse when provider is
explicit ``pollinations``; callers with ``auto`` should catch and fall back to synthetic.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from urllib.parse import quote

import httpx

from content_engine.ffmpeg_util import run_ffmpeg
from content_engine.visuals import AssetLicense

CLASSIC_BASE = "https://image.pollinations.ai/prompt"
MIN_IMAGE_BYTES = 10_240
DEFAULT_TIMEOUT_SEC = 45.0
MAX_ATTEMPTS = 3  # initial + 2 retries


class VisualGateRefuse(RuntimeError):
    """Hard refuse — do not silently substitute another visual provider."""


def deterministic_seed(*, scene_index: int, text: str) -> int:
    digest = hashlib.sha256(f"{scene_index}:{text}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 2_147_483_647


def pollinations_url(
    visual_query: str,
    *,
    width: int,
    height: int,
    seed: int,
    nologo: bool = True,
) -> str:
    q = quote((visual_query or "abstract neon background").strip() or "abstract", safe="")
    # Classic free endpoint; area may be capped server-side — document honestly in README.
    params = f"?width={int(width)}&height={int(height)}&seed={int(seed)}"
    if nologo:
        params += "&nologo=true"
    return f"{CLASSIC_BASE}/{q}{params}"


def download_pollinations_image(
    visual_query: str,
    dest: Path,
    *,
    width: int,
    height: int,
    seed: int,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = pollinations_url(visual_query, width=width, height=height, seed=seed)
    last_err = "unknown"
    for attempt in range(MAX_ATTEMPTS):
        try:
            with httpx.Client(timeout=timeout_sec, follow_redirects=True) as client:
                resp = client.get(url)
            if resp.status_code == 402:
                retry_after = float(resp.headers.get("Retry-After") or "45")
                last_err = f"HTTP 402 rate-limit Retry-After={retry_after}"
                if attempt + 1 < MAX_ATTEMPTS:
                    time.sleep(min(max(retry_after, 1.0), 60.0))
                    continue
                break
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code}"
                if attempt + 1 < MAX_ATTEMPTS:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
            body = resp.content
            if len(body) < MIN_IMAGE_BYTES:
                last_err = f"image too small ({len(body)} B < {MIN_IMAGE_BYTES})"
                if attempt + 1 < MAX_ATTEMPTS:
                    time.sleep(1.0)
                    continue
                break
            dest.write_bytes(body)
            return dest
        except Exception as exc:  # noqa: BLE001
            last_err = f"{type(exc).__name__}: {exc}"
            if attempt + 1 < MAX_ATTEMPTS:
                time.sleep(1.5 * (attempt + 1))
                continue
            break
    raise VisualGateRefuse(
        f"pollinations download failed for query={visual_query!r}: {last_err}"
    )


def ken_burns_zoompan_filter(
    *,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
) -> str:
    """Build zoompan vf string (smooth ease-in zoom, centered)."""
    frames = max(int(round(max(0.5, duration_sec) * fps)), fps)
    # Start at 1.0, ease toward ~1.18 over the clip
    z = "min(1.0+0.0012*on,1.18)"
    return (
        f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
        f"crop={width * 2}:{height * 2},"
        f"zoompan=z='{z}':d={frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"s={width}x{height}:fps={fps}"
    )


def ken_burns_from_image(
    image: Path,
    out_mp4: Path,
    *,
    duration_sec: float,
    width: int,
    height: int,
    fps: int,
) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    dur = max(0.5, float(duration_sec))
    vf = ken_burns_zoompan_filter(width=width, height=height, fps=fps, duration_sec=dur)
    run_ffmpeg(
        [
            "-loop",
            "1",
            "-i",
            str(image),
            "-t",
            f"{dur:.3f}",
            "-vf",
            vf,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ]
    )
    return out_mp4


def make_pollinations_clip(
    out_mp4: Path,
    *,
    visual_query: str,
    duration_sec: float,
    width: int,
    height: int,
    fps: int,
    scene_index: int = 0,
    scene_text: str = "",
    allow_network: bool = True,
) -> tuple[Path, AssetLicense]:
    if not allow_network:
        raise VisualGateRefuse(
            "pollinations refused under --offline / --offline-tts (no network visuals)"
        )
    seed = deterministic_seed(scene_index=scene_index, text=scene_text or visual_query)
    still = out_mp4.with_suffix(".pollinations.jpg")
    download_pollinations_image(
        visual_query,
        still,
        width=width,
        height=height,
        seed=seed,
    )
    ken_burns_from_image(
        still,
        out_mp4,
        duration_sec=duration_sec,
        width=width,
        height=height,
        fps=fps,
    )
    still.unlink(missing_ok=True)
    lic = AssetLicense(
        provider="pollinations",
        query=visual_query,
        license="Pollinations Classic (best-effort; rate-limited; may include wordmark)",
        source_url=pollinations_url(visual_query, width=width, height=height, seed=seed),
        attribution="image.pollinations.ai (no API key; not a quality/PASS claim)",
        local_path=str(out_mp4),
    )
    return out_mp4, lic


def probe_pollinations_reachable(*, timeout_sec: float = 8.0) -> dict:
    """Doctor helper — does not download a full scene image."""
    url = pollinations_url("dup content engine doctor probe", width=64, height=64, seed=1)
    try:
        with httpx.Client(timeout=timeout_sec, follow_redirects=True) as client:
            # HEAD may 405; GET small probe
            resp = client.get(url)
        # 503 = overloaded but host answers (not offline)
        up = resp.status_code in {200, 402, 503}
        return {
            "reachable": up,
            "status_code": resp.status_code,
            "note": "200=ok, 402=rate-limit, 503=busy; offline → skip. Classic area/logo limits apply.",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "reachable": False,
            "status_code": None,
            "note": f"{type(exc).__name__}: {exc}",
        }
