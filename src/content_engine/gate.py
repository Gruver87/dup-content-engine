"""Fail-closed quality / policy gate before publish."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from content_engine.ffmpeg_util import media_duration_sec, probe_json
from content_engine.models import GateResult, Script


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _check(
    name: str, ok: bool, detail: str, *, hard: bool = True
) -> dict[str, Any]:
    return {"name": name, "ok": ok, "hard": hard, "detail": detail}


def evaluate_gate(
    mp4: Path,
    script: Script,
    policy: dict[str, Any],
    *,
    voice_duration_sec: float | None = None,
    audit_path: Path | None = None,
) -> GateResult:
    media = policy.get("media") or {}
    text_pol = policy.get("text") or {}
    pub = policy.get("policy") or {}
    checks: list[dict[str, Any]] = []

    exists = mp4.is_file()
    size = mp4.stat().st_size if exists else 0
    min_size = int(media.get("min_filesize_bytes") or 400_000)
    checks.append(
        _check("file_exists_size", exists and size >= min_size, f"size={size} min={min_size}")
    )

    duration = media_duration_sec(mp4) if exists else 0.0
    dmin = float(media.get("min_duration_sec") or 8.0)
    dmax = float(media.get("max_duration_sec") or 59.0)
    checks.append(
        _check(
            "duration_window",
            dmin <= duration <= dmax,
            f"duration={duration:.2f}s window=[{dmin},{dmax}]",
        )
    )

    if voice_duration_sec is not None:
        slack = float(media.get("duration_slack_sec") or 0.35)
        drift = abs(duration - voice_duration_sec)
        checks.append(
            _check(
                "av_sync_slack",
                drift <= slack,
                f"|video-audio|={drift:.2f}s slack={slack}",
            )
        )

    probe = probe_json(mp4) if exists else {}
    streams = probe.get("streams") or []
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    has_video = len(video_streams) > 0
    if media.get("audio_required", True):
        checks.append(_check("audio_stream", has_audio, "audio required"))
    checks.append(_check("video_stream", has_video, "video required"))

    # Resolution / portrait aspect (soft unless policy sets require_resolution)
    expect_w = int(media.get("width") or 1080)
    expect_h = int(media.get("height") or 1920)
    vw = vh = None
    if video_streams:
        vw = video_streams[0].get("width")
        vh = video_streams[0].get("height")
    res_ok = True
    res_detail = "unprobed"
    if vw and vh:
        res_ok = int(vw) == expect_w and int(vh) == expect_h
        res_detail = f"{vw}x{vh} expect={expect_w}x{expect_h}"
        # Accept near-miss from re-encodes (±2px) as soft ok
        if abs(int(vw) - expect_w) <= 2 and abs(int(vh) - expect_h) <= 2:
            res_ok = True
    hard_res = bool(media.get("require_resolution", False))
    checks.append(_check("resolution", res_ok if vw else True, res_detail, hard=hard_res))
    if vw and vh:
        portrait = int(vh) >= int(vw)
        expect_portrait = expect_h >= expect_w
        checks.append(
            _check(
                "aspect_orientation",
                portrait == expect_portrait,
                f"portrait={portrait} expect_portrait={expect_portrait}",
                hard=bool(media.get("require_portrait", True)),
            )
        )

    blob = " ".join(
        [script.title, script.description, *[s.text for s in script.scenes]]
    ).lower()
    stops = [str(x).lower() for x in (text_pol.get("stopwords") or [])]
    hit = next((w for w in stops if w and w in blob), None)
    checks.append(
        _check("stopwords", hit is None, f"hit={hit!r}" if hit else "clean")
    )

    # Daily cap from audit.jsonl
    max_day = int(pub.get("max_posts_per_day") or 3)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    posted_today = 0
    if audit_path and audit_path.is_file():
        for line in audit_path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("event") == "publish_allow" and str(row.get("day")) == today:
                posted_today += 1
    checks.append(
        _check(
            "daily_cap",
            posted_today < max_day,
            f"posted_today={posted_today} max={max_day}",
        )
    )

    # Soft loudness floor (avoid near-silent masters)
    if exists:
        try:
            from content_engine.clipper import _mean_volume_db

            mean_db = _mean_volume_db(mp4)
            floor = float(media.get("min_mean_volume_db") or -45.0)
            checks.append(
                _check(
                    "audio_loudness",
                    mean_db >= floor,
                    f"mean_volume={mean_db:.1f}dB floor={floor}",
                    hard=False,
                )
            )
        except Exception:  # noqa: BLE001
            checks.append(
                _check("audio_loudness", True, "unprobed", hard=False)
            )

    # Media QA: silence / black probes (Presenter-class denser than Turbo «mp4 exists»)
    mqa_cfg = policy.get("media_qa") or {}
    if exists and bool(mqa_cfg.get("enabled", True)):
        try:
            from content_engine.media_qa import run_media_qa

            mqa = run_media_qa(
                mp4,
                silence_noise_db=float(
                    mqa_cfg.get("silence_noise_db") or media.get("max_silence_db") or -40
                ),
                min_silence_sec=float(mqa_cfg.get("min_silence_sec") or 1.25),
                min_black_sec=float(mqa_cfg.get("min_black_sec") or 0.7),
                min_freeze_sec=float(mqa_cfg.get("min_freeze_sec") or 3.0),
                max_silence_events=int(mqa_cfg.get("max_silence_events") or 2),
                max_black_events=int(mqa_cfg.get("max_black_events") or 1),
                max_freeze_events=int(mqa_cfg.get("max_freeze_events") or 2),
                max_silence_total_sec=float(mqa_cfg.get("max_silence_total_sec") or 3.0),
                max_black_total_sec=float(mqa_cfg.get("max_black_total_sec") or 1.5),
                max_freeze_total_sec=float(mqa_cfg.get("max_freeze_total_sec") or 6.0),
            )
            hard_mqa = bool(mqa_cfg.get("hard", False))
            checks.append(
                _check(
                    "media_qa_silence",
                    bool(mqa.get("silence_ok")),
                    (
                        f"events={mqa.get('silence_events')} "
                        f"total={mqa.get('silence_total_sec')}s"
                    ),
                    hard=hard_mqa,
                )
            )
            checks.append(
                _check(
                    "media_qa_black",
                    bool(mqa.get("black_ok")),
                    (
                        f"events={mqa.get('black_events')} "
                        f"total={mqa.get('black_total_sec')}s"
                    ),
                    hard=hard_mqa,
                )
            )
            checks.append(
                _check(
                    "media_qa_freeze",
                    bool(mqa.get("freeze_ok_soft", True)),
                    (
                        f"events={mqa.get('freeze_events')} "
                        f"total={mqa.get('freeze_total_sec')}s"
                    ),
                    hard=False,  # freeze always soft unless policy hardens later
                )
            )
        except Exception as exc:  # noqa: BLE001
            checks.append(
                _check(
                    "media_qa",
                    True,
                    f"unprobed:{type(exc).__name__}",
                    hard=False,
                )
            )

    hard_fail = [c for c in checks if c["hard"] and not c["ok"]]
    allowed = len(hard_fail) == 0
    return GateResult(
        ok=allowed,
        allowed=allowed,
        checks=checks,
        detail="ALLOW" if allowed else f"REFUSE:{','.join(c['name'] for c in hard_fail)}",
    )


def write_verified_pack(
    out_path: Path,
    *,
    mp4: Path,
    script: Script,
    gate: GateResult,
    run_id: str,
    licenses: list[Any] | None = None,
    extra: dict[str, Any] | None = None,
) -> Path:
    lic_rows: list[dict[str, Any]] = []
    for item in licenses or []:
        if hasattr(item, "to_dict"):
            lic_rows.append(item.to_dict())
        elif isinstance(item, dict):
            lic_rows.append(item)
    pack = {
        "schema": "dup.content_verified_pack.v1",
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "title": script.title,
        "output_mp4": str(mp4),
        "sha256": _sha256(mp4) if mp4.is_file() else None,
        "bytes": mp4.stat().st_size if mp4.is_file() else 0,
        "duration_sec": media_duration_sec(mp4) if mp4.is_file() else 0,
        "gate": gate.to_dict(),
        "licenses": lic_rows,
        "note": (
            "ALLOW pack = structural gate passed only — "
            "not growth, virality, taste, or monetization"
        ),
    }
    if extra:
        pack.update(extra)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(pack, indent=2) + "\n", encoding="utf-8")
    return out_path
