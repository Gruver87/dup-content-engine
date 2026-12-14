"""Opt-in Whisper word captions — always labeled asr_estimated (not Edge/CapCut)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def whisper_word_track(
    audio_or_video: Path,
    *,
    language: str | None = None,
    model_size: str = "base",
) -> dict[str, Any]:
    """
    Return words with timing_kind=asr_estimated.
    Requires faster-whisper extra. Never silent-fallback to 'verified'.
    """
    if not audio_or_video.is_file():
        return {
            "ok": False,
            "error": "media missing",
            "honesty": "whisper path not run",
        }
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        return {
            "ok": False,
            "error": "faster-whisper not installed — pip install 'dup-content-engine[whisper]'",
            "timing_kind": "asr_estimated",
            "honesty": "Whisper captions are opt-in ASR estimates, not measurements",
        }

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(audio_or_video),
        language=(language or None),
        word_timestamps=True,
        vad_filter=True,
    )
    words: list[dict[str, Any]] = []
    seg_rows: list[dict[str, Any]] = []
    for seg in segments:
        seg_rows.append(
            {
                "start": float(seg.start),
                "end": float(seg.end),
                "text": (seg.text or "").strip(),
            }
        )
        for w in seg.words or []:
            words.append(
                {
                    "text": (w.word or "").strip(),
                    "offset_sec": float(w.start),
                    "duration_sec": max(0.04, float(w.end) - float(w.start)),
                    "end_sec": float(w.end),
                    "timing_kind": "asr_estimated",
                    "confidence": float(getattr(w, "probability", 0.0) or 0.0),
                }
            )

    return {
        "ok": True,
        "schema": "dup.content_caption_whisper.v1",
        "timing_kind": "asr_estimated",
        "model_size": model_size,
        "language": getattr(info, "language", language),
        "language_probability": float(getattr(info, "language_probability", 0.0) or 0.0),
        "words": words,
        "segments": seg_rows,
        "honesty": (
            "ASR estimate via faster-whisper — not Edge WordBoundary, "
            "not CapCut karaoke, not audio-verified measurement"
        ),
    }


def write_whisper_captions(
    media: Path,
    out_dir: Path,
    *,
    language: str | None = None,
    model_size: str = "base",
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    result = whisper_word_track(media, language=language, model_size=model_size)
    json_path = out_dir / "captions.whisper.json"
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    result["written"] = str(json_path)
    # Simple SRT from segments when present
    if result.get("ok") and result.get("segments"):
        srt_path = out_dir / "captions.whisper.srt"
        lines: list[str] = []
        for i, seg in enumerate(result["segments"], start=1):
            lines.append(str(i))
            lines.append(
                f"{_srt_ts(seg['start'])} --> {_srt_ts(seg['end'])}"
            )
            lines.append(seg.get("text") or "")
            lines.append("")
        srt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        result["srt"] = str(srt_path)
    return result


def _srt_ts(sec: float) -> str:
    if sec < 0:
        sec = 0
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
