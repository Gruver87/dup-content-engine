"""Forced-align Edge words vs ASR — only then timing_kind=audio_verified."""

from __future__ import annotations

import re
from pathlib import Path
from statistics import median
from typing import Any


_PUNCT = re.compile(r"[^\w\s]+", re.UNICODE)


def normalize_token(text: str) -> str:
    t = (text or "").strip().lower()
    t = _PUNCT.sub("", t)
    return t.strip()


def align_edge_to_asr(
    edge_words: list[dict[str, Any]],
    asr_words: list[dict[str, Any]],
    *,
    max_median_drift_sec: float = 0.08,
    min_match_ratio: float = 0.70,
) -> dict[str, Any]:
    """
    Sequential text match Edge → ASR. Upgrade to audio_verified only when
    match_ratio ≥ min and median |offset drift| ≤ max.
    Never invents alignment when ASR empty.
    """
    if not edge_words:
        return {
            "ok": False,
            "words": [],
            "timing_summary": "empty",
            "honesty": "no edge words",
        }
    if not asr_words:
        return {
            "ok": False,
            "words": [dict(w) for w in edge_words],
            "timing_summary": "asr_missing",
            "honesty": "no ASR words — cannot claim audio_verified",
        }

    asr_norm = [(normalize_token(str(w.get("text") or "")), w) for w in asr_words]
    asr_norm = [(n, w) for n, w in asr_norm if n]

    annotated: list[dict[str, Any]] = []
    drifts: list[float] = []
    j = 0
    matched = 0
    for ew in edge_words:
        row = dict(ew)
        et = normalize_token(str(row.get("text") or ""))
        edge_off = float(row.get("offset_sec") or 0.0)
        hit = None
        if et:
            for k in range(j, len(asr_norm)):
                if asr_norm[k][0] == et:
                    hit = asr_norm[k][1]
                    j = k + 1
                    break
                # allow ASR ahead by one skip token (filler)
                if k + 1 < len(asr_norm) and asr_norm[k + 1][0] == et:
                    hit = asr_norm[k + 1][1]
                    j = k + 2
                    break
        if hit is not None:
            asr_off = float(hit.get("offset_sec") or 0.0)
            drift = abs(edge_off - asr_off)
            drifts.append(drift)
            matched += 1
            row["align_asr_offset_sec"] = round(asr_off, 3)
            row["align_drift_sec"] = round(drift, 3)
            row["align_matched"] = True
        else:
            row["align_matched"] = False
        annotated.append(row)

    n = len(edge_words)
    match_ratio = matched / n if n else 0.0
    med = float(median(drifts)) if drifts else None
    verified = (
        match_ratio >= min_match_ratio
        and med is not None
        and med <= max_median_drift_sec
    )
    if verified:
        for row in annotated:
            if row.get("align_matched"):
                row["timing_kind"] = "audio_verified"
            elif not row.get("timing_kind"):
                row["timing_kind"] = "tts_declared"
        summary = "audio_verified"
    else:
        # Preserve prior kinds (tts_declared / audio_window_ok); never fake verified
        for row in annotated:
            if not row.get("timing_kind"):
                row["timing_kind"] = "tts_declared"
        summary = "align_failed" if drifts else "align_no_match"

    return {
        "ok": verified,
        "words": annotated,
        "timing_summary": summary,
        "matched": matched,
        "edge_count": n,
        "asr_count": len(asr_words),
        "match_ratio": round(match_ratio, 3),
        "median_drift_sec": round(med, 4) if med is not None else None,
        "max_median_drift_sec": max_median_drift_sec,
        "min_match_ratio": min_match_ratio,
        "honesty": (
            "audio_verified only when Edge offsets match ASR (faster-whisper) "
            f"median drift ≤ {max_median_drift_sec}s and match_ratio ≥ {min_match_ratio} "
            "— not CapCut karaoke, not window-only audio_window_ok"
        ),
    }


def verify_edge_words_against_audio(
    edge_words: list[dict[str, Any]],
    audio_or_video: Path,
    *,
    language: str | None = None,
    model_size: str = "base",
    max_median_drift_sec: float = 0.08,
    min_match_ratio: float = 0.70,
) -> dict[str, Any]:
    """Run Whisper ASR on audio, then align. Soft-fail if whisper missing."""
    from content_engine.caption_whisper import whisper_word_track

    asr = whisper_word_track(
        audio_or_video, language=language, model_size=model_size
    )
    if not asr.get("ok"):
        return {
            "ok": False,
            "words": [dict(w) for w in edge_words],
            "timing_summary": "whisper_unavailable",
            "whisper": asr,
            "honesty": (
                "forced-align skipped — install 'dup-content-engine[whisper]'; "
                "no audio_verified without ASR measurement"
            ),
        }
    result = align_edge_to_asr(
        edge_words,
        list(asr.get("words") or []),
        max_median_drift_sec=max_median_drift_sec,
        min_match_ratio=min_match_ratio,
    )
    result["whisper_model"] = asr.get("model_size")
    result["whisper_language"] = asr.get("language")
    return result
