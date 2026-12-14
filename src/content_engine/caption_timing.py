"""Honest timing_kind labels for Edge word cues (no fake audio_verified)."""

from __future__ import annotations

from typing import Any


def annotate_edge_words(
    words: list[dict[str, Any]],
    *,
    scene_duration_sec: float,
    max_drift_sec: float = 0.08,
) -> dict[str, Any]:
    """
    Mark words:
      - tts_declared: Edge WordBoundary as provided
      - audio_window_ok: entire track fits inside scene audio window (drift ≤ max)
    Never upgrades to audio_verified without a separate forced-align measurement.
    """
    if not words:
        return {
            "words": [],
            "timing_summary": "empty",
            "honesty": "no words",
        }
    annotated: list[dict[str, Any]] = []
    outside = 0
    for w in words:
        row = dict(w)
        off = float(row.get("offset_sec") or 0.0)
        dur = float(row.get("duration_sec") or 0.0)
        end = off + dur
        row["timing_kind"] = "tts_declared"
        if off < -max_drift_sec or end > scene_duration_sec + max_drift_sec:
            outside += 1
            row["window_ok"] = False
        else:
            row["window_ok"] = True
        annotated.append(row)

    last_end = max(
        float(w.get("offset_sec") or 0) + float(w.get("duration_sec") or 0)
        for w in annotated
    )
    drift = abs(last_end - scene_duration_sec)
    window_ok = outside == 0 and drift <= max(0.35, max_drift_sec * 4)
    if window_ok:
        for row in annotated:
            if row.get("window_ok"):
                row["timing_kind"] = "audio_window_ok"

    return {
        "words": annotated,
        "timing_summary": "audio_window_ok" if window_ok else "tts_declared",
        "outside_count": outside,
        "last_end_sec": round(last_end, 3),
        "scene_duration_sec": round(scene_duration_sec, 3),
        "drift_sec": round(drift, 3),
        "honesty": (
            "tts_declared = Edge WordBoundary; audio_window_ok = cues fit scene "
            "audio duration — not forced-align audio_verified / not Whisper"
        ),
    }
