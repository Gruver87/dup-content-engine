"""Wave 5: forced-align Edge↔ASR → audio_verified (synthetic; no Whisper required)."""

from __future__ import annotations

from pathlib import Path

from content_engine.caption_align import (
    align_edge_to_asr,
    normalize_token,
    verify_edge_words_against_audio,
)

ROOT = Path(__file__).resolve().parents[1]


def test_normalize_token():
    assert normalize_token("Hello,") == "hello"
    assert normalize_token("  WORLD! ") == "world"


def test_align_upgrades_to_audio_verified_when_drift_ok():
    edge = [
        {"text": "Hello", "offset_sec": 0.00, "duration_sec": 0.3, "timing_kind": "audio_window_ok"},
        {"text": "world", "offset_sec": 0.40, "duration_sec": 0.4, "timing_kind": "audio_window_ok"},
    ]
    asr = [
        {"text": "Hello", "offset_sec": 0.02, "duration_sec": 0.28},
        {"text": "world", "offset_sec": 0.41, "duration_sec": 0.39},
    ]
    res = align_edge_to_asr(edge, asr, max_median_drift_sec=0.08, min_match_ratio=0.7)
    assert res["ok"] is True
    assert res["timing_summary"] == "audio_verified"
    assert all(w["timing_kind"] == "audio_verified" for w in res["words"])


def test_align_fails_when_drift_large():
    edge = [
        {"text": "Hello", "offset_sec": 0.0, "duration_sec": 0.3, "timing_kind": "tts_declared"},
        {"text": "world", "offset_sec": 0.4, "duration_sec": 0.3, "timing_kind": "tts_declared"},
    ]
    asr = [
        {"text": "Hello", "offset_sec": 0.5, "duration_sec": 0.3},
        {"text": "world", "offset_sec": 1.0, "duration_sec": 0.3},
    ]
    res = align_edge_to_asr(edge, asr, max_median_drift_sec=0.08, min_match_ratio=0.7)
    assert res["ok"] is False
    assert res["timing_summary"] == "align_failed"
    assert "audio_verified" not in {w["timing_kind"] for w in res["words"]}


def test_align_no_asr_never_verified():
    edge = [{"text": "x", "offset_sec": 0.0, "duration_sec": 0.2, "timing_kind": "tts_declared"}]
    res = align_edge_to_asr(edge, [])
    assert res["ok"] is False
    assert res["timing_summary"] == "asr_missing"


def test_verify_against_missing_media_honest():
    edge = [{"text": "hi", "offset_sec": 0.0, "duration_sec": 0.2}]
    res = verify_edge_words_against_audio(edge, ROOT / "nope.wav")
    assert res["ok"] is False
    # Either media missing or whisper missing — never audio_verified
    kinds = {w.get("timing_kind") for w in res.get("words") or []}
    assert "audio_verified" not in kinds
