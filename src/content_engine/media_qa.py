"""Media QA probes — denser than «mp4 exists». Structural only; not taste/virality."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from content_engine.ffmpeg_util import (
    FFmpegError,
    ffmpeg_bin,
    media_duration_sec,
    probe_json,
    run_ffmpeg,
)


@dataclass
class MediaQaFinding:
    kind: str
    start: float
    end: float
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "start": round(self.start, 3),
            "end": round(self.end, 3),
            "duration": round(max(0.0, self.end - self.start), 3),
            "detail": self.detail,
        }


def _run_detect(args: list[str]) -> str:
    # Intentionally do not raise on non-zero — filters write to stderr
    from content_engine.ffmpeg_util import FFmpegError

    try:
        proc = run_ffmpeg(args, check=False)
    except FFmpegError as exc:
        return str(exc)
    return (proc.stderr or "") + "\n" + (proc.stdout or "")


def detect_silence(
    mp4: Path,
    *,
    noise_db: float = -40.0,
    min_silence_sec: float = 1.25,
) -> list[MediaQaFinding]:
    if not mp4.is_file():
        return []
    err = _run_detect(
        [
            "-i",
            str(mp4),
            "-af",
            f"silencedetect=noise={noise_db}dB:d={min_silence_sec}",
            "-f",
            "null",
            "-",
        ]
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", err)]
    out: list[MediaQaFinding] = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else s + min_silence_sec
        out.append(
            MediaQaFinding("silence", s, e, f"noise<{noise_db}dB min={min_silence_sec}s")
        )
    return out


def detect_black_frames(
    mp4: Path,
    *,
    min_black_sec: float = 0.7,
    pic_th: float = 0.98,
) -> list[MediaQaFinding]:
    if not mp4.is_file():
        return []
    err = _run_detect(
        [
            "-i",
            str(mp4),
            "-vf",
            f"blackdetect=d={min_black_sec}:pic_th={pic_th}",
            "-an",
            "-f",
            "null",
            "-",
        ]
    )
    # black_start:0.1 black_end:1.2 black_duration:1.1
    out: list[MediaQaFinding] = []
    for m in re.finditer(
        r"black_start:(?P<s>[0-9.]+)\s+black_end:(?P<e>[0-9.]+)",
        err,
    ):
        s, e = float(m.group("s")), float(m.group("e"))
        out.append(MediaQaFinding("black", s, e, f"pic_th={pic_th}"))
    return out


def detect_freeze_frames(
    mp4: Path,
    *,
    min_freeze_sec: float = 3.0,
    noise: float = 0.003,
) -> list[MediaQaFinding]:
    """ffmpeg freezedetect — soft structural freeze ranges (not taste)."""
    if not mp4.is_file():
        return []
    err = _run_detect(
        [
            "-i",
            str(mp4),
            "-vf",
            f"freezedetect=n={noise}:d={min_freeze_sec}",
            "-an",
            "-f",
            "null",
            "-",
        ]
    )
    # freeze_start: 1.2  freeze_end: 4.5  freeze_duration: 3.3
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([0-9.]+)", err)]
    ends = [float(x) for x in re.findall(r"freeze_end:\s*([0-9.]+)", err)]
    out: list[MediaQaFinding] = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else s + min_freeze_sec
        out.append(
            MediaQaFinding(
                "freeze",
                s,
                e,
                f"n={noise} min={min_freeze_sec}s",
            )
        )
    return out


def measure_loudness(mp4: Path) -> dict[str, Any]:
    """EBU R128 via ffmpeg ebur128 — soft numbers for denser QA."""
    if not mp4.is_file():
        return {"ok": False, "error": "missing"}
    err = _run_detect(
        [
            "-i",
            str(mp4),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ]
    )
    # Prefer Summary block (avoids matching live M:/S: lines)
    summary = err
    if "Summary:" in err:
        summary = err.split("Summary:", 1)[1]

    def _f(pat: str, text: str = summary) -> float | None:
        m = re.search(pat, text)
        if not m:
            return None
        try:
            return float(m.group(1))
        except ValueError:
            return None

    integrated = _f(r"I:\s+([-\d.]+)\s+LUFS")
    lra = _f(r"LRA:\s+([-\d.]+)\s+LU")
    true_peak = _f(r"(?:True peak:.*?Peak:\s+|Peak:\s+)([-\d.]+)\s+dBFS", summary)
    if true_peak is None:
        true_peak = _f(r"TPK:\s+([-\d.]+)\s+dBFS", err)
    return {
        "ok": integrated is not None,
        "lufs_integrated": integrated,
        "lra": lra,
        "true_peak_dbtp": true_peak,
        "raw_snippet": err[-800:],
        "note": "ffmpeg ebur128 — soft structural loudness, not mastering taste claim",
    }


def write_contact_sheet(
    mp4: Path,
    out_jpg: Path,
    *,
    cols: int = 4,
    rows: int = 3,
) -> dict[str, Any]:
    """12-cell visual probe — evidence artifact, not beauty grade."""
    if not mp4.is_file():
        return {"ok": False, "path": None, "error": "missing_mp4"}
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    n = max(1, cols * rows)
    dur = media_duration_sec(mp4) or float(n)
    fps = n / max(dur, 0.5)
    try:
        run_ffmpeg(
            [
                "-i",
                str(mp4),
                "-vf",
                f"fps={fps:.6f},scale=160:-1,tile={cols}x{rows}",
                "-frames:v",
                "1",
                "-q:v",
                "4",
                str(out_jpg),
            ]
        )
    except FFmpegError as exc:
        return {
            "ok": False,
            "path": None,
            "error": type(exc).__name__,
            "detail": str(exc)[-400:],
        }
    return {
        "ok": out_jpg.is_file() and out_jpg.stat().st_size > 100,
        "path": str(out_jpg) if out_jpg.is_file() else None,
        "tiles": f"{cols}x{rows}",
        "note": "structural contact sheet — not taste/virality",
    }


def probe_streams_summary(mp4: Path) -> dict[str, Any]:
    if not mp4.is_file():
        return {"ok": False}
    try:
        raw = probe_json(mp4)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": type(exc).__name__}
    streams = raw.get("streams") or []
    fmt = raw.get("format") or {}
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur = None
    try:
        dur = float(fmt.get("duration") or 0) or media_duration_sec(mp4)
    except (TypeError, ValueError):
        dur = media_duration_sec(mp4)
    return {
        "ok": True,
        "duration_sec": round(float(dur or 0), 3) if dur else None,
        "has_video": v is not None,
        "has_audio": a is not None,
        "width": int(v["width"]) if v and v.get("width") else None,
        "height": int(v["height"]) if v and v.get("height") else None,
        "video_codec": (v or {}).get("codec_name"),
        "audio_codec": (a or {}).get("codec_name"),
    }


def run_media_qa(
    mp4: Path,
    *,
    silence_noise_db: float = -40.0,
    min_silence_sec: float = 1.25,
    min_black_sec: float = 0.7,
    max_silence_events: int = 2,
    max_black_events: int = 1,
    max_silence_total_sec: float = 3.0,
    max_black_total_sec: float = 1.5,
    min_freeze_sec: float = 3.0,
    max_freeze_events: int = 2,
    max_freeze_total_sec: float = 6.0,
    target_lufs: float = -14.0,
    lufs_tolerance: float = 6.0,
    max_true_peak_dbtp: float = -1.0,
    expected_duration_sec: float | None = None,
    duration_drift_tol_sec: float = 1.5,
    contact_sheet_path: Path | None = None,
) -> dict[str, Any]:
    """Return findings + pass/fail for soft/hard gate wiring."""
    sil = detect_silence(mp4, noise_db=silence_noise_db, min_silence_sec=min_silence_sec)
    blk = detect_black_frames(mp4, min_black_sec=min_black_sec)
    frz = detect_freeze_frames(mp4, min_freeze_sec=min_freeze_sec)
    loud = measure_loudness(mp4)
    streams = probe_streams_summary(mp4)
    sil_total = sum(f.end - f.start for f in sil)
    blk_total = sum(f.end - f.start for f in blk)
    frz_total = sum(f.end - f.start for f in frz)
    silence_ok = len(sil) <= max_silence_events and sil_total <= max_silence_total_sec
    black_ok = len(blk) <= max_black_events and blk_total <= max_black_total_sec
    freeze_ok = len(frz) <= max_freeze_events and frz_total <= max_freeze_total_sec
    warnings: list[str] = []
    lufs_ok = True
    peak_ok = True
    if loud.get("lufs_integrated") is not None:
        I = float(loud["lufs_integrated"])
        if abs(I - target_lufs) > lufs_tolerance:
            lufs_ok = False
            warnings.append(
                f"lufs_soft: I={I} target={target_lufs}±{lufs_tolerance}"
            )
    if loud.get("true_peak_dbtp") is not None:
        tp = float(loud["true_peak_dbtp"])
        if tp > max_true_peak_dbtp:
            peak_ok = False
            warnings.append(f"true_peak_soft: {tp} > {max_true_peak_dbtp}")
    if not freeze_ok:
        warnings.append(
            f"freeze_soft: events={len(frz)} total={frz_total:.2f}s"
        )
    duration_drift: dict[str, Any] | None = None
    if expected_duration_sec is not None and streams.get("duration_sec") is not None:
        measured = float(streams["duration_sec"])
        drift = abs(measured - float(expected_duration_sec))
        drift_ok = drift <= duration_drift_tol_sec
        duration_drift = {
            "expected_sec": round(float(expected_duration_sec), 3),
            "measured_sec": round(measured, 3),
            "drift_sec": round(drift, 3),
            "tol_sec": duration_drift_tol_sec,
            "ok_soft": drift_ok,
        }
        if not drift_ok:
            warnings.append(
                f"duration_drift_soft: {drift:.2f}s > {duration_drift_tol_sec}s"
            )
    contact = None
    if contact_sheet_path is not None:
        contact = write_contact_sheet(mp4, contact_sheet_path)
        if not contact.get("ok"):
            warnings.append("contact_sheet_soft: write_failed")
    # Loudness/freeze stay soft for overall ok unless policy hardens later
    return {
        "schema": "dup.content_media_qa.v1",
        "ok": silence_ok and black_ok,
        "silence_ok": silence_ok,
        "black_ok": black_ok,
        "freeze_ok_soft": freeze_ok,
        "lufs_ok_soft": lufs_ok,
        "true_peak_ok_soft": peak_ok,
        "silence_events": len(sil),
        "black_events": len(blk),
        "freeze_events": len(frz),
        "silence_total_sec": round(sil_total, 3),
        "black_total_sec": round(blk_total, 3),
        "freeze_total_sec": round(frz_total, 3),
        "loudness": loud,
        "streams": streams,
        "duration_drift": duration_drift,
        "contact_sheet": contact,
        "warnings": warnings,
        "findings": [f.to_dict() for f in sil + blk + frz],
        "note": (
            "Media QA = ffmpeg silence/black/freeze + ebur128 + contact sheet — "
            "structural integrity, not taste, virality, or brand-safety; "
            "LUFS/TP/freeze/drift are soft warnings"
        ),
        "ffmpeg": ffmpeg_bin(),
    }
