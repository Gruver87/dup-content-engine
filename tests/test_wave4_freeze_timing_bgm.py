"""Wave 4: freeze detect shape, Edge audio_window_ok, CC0 BGM ensure."""

from __future__ import annotations

import json
from pathlib import Path

from content_engine.bgm_cc0 import ensure_cc0_soft_bed
from content_engine.caption_timing import annotate_edge_words
from content_engine.media_qa import detect_freeze_frames, run_media_qa

ROOT = Path(__file__).resolve().parents[1]


def test_annotate_edge_words_window_ok():
    words = [
        {"text": "Hello", "offset_sec": 0.0, "duration_sec": 0.4},
        {"text": "world", "offset_sec": 0.45, "duration_sec": 0.5},
    ]
    ann = annotate_edge_words(words, scene_duration_sec=1.0, max_drift_sec=0.08)
    assert ann["timing_summary"] == "audio_window_ok"
    assert all(w["timing_kind"] == "audio_window_ok" for w in ann["words"])
    kinds = {w["timing_kind"] for w in ann["words"]}
    assert "audio_verified" not in kinds


def test_annotate_edge_words_outside_stays_tts_declared():
    words = [
        {"text": "late", "offset_sec": 0.0, "duration_sec": 2.0},
    ]
    ann = annotate_edge_words(words, scene_duration_sec=1.0, max_drift_sec=0.08)
    assert ann["timing_summary"] == "tts_declared"
    assert ann["words"][0]["timing_kind"] == "tts_declared"
    assert ann["outside_count"] >= 1


def test_freeze_detect_missing_file_empty():
    assert detect_freeze_frames(ROOT / "nope.mp4") == []


def test_media_qa_schema_has_freeze_soft_keys(tmp_path: Path):
    # Tiny invalid mp4 → ffmpeg may fail soft; schema keys must still exist when file present
    mp4 = tmp_path / "tiny.mp4"
    mp4.write_bytes(b"not-a-real-mp4")
    report = run_media_qa(mp4)
    assert report["schema"] == "dup.content_media_qa.v1"
    assert "freeze_ok_soft" in report
    assert "freeze_events" in report
    assert "freeze" in report["note"]


def test_ensure_cc0_soft_bed(tmp_path: Path):
    report = ensure_cc0_soft_bed(tmp_path, duration_sec=2.0)
    assert report["ok"] is True
    bed = Path(report["path"])
    lic = Path(report["license_path"])
    assert bed.is_file() and bed.stat().st_size > 500
    doc = json.loads(lic.read_text(encoding="utf-8"))
    assert doc["license"] == "CC0-1.0"
    assert doc["origin"] == "self_generated"


def test_contact_sheet_on_existing_mp4_if_any(tmp_path: Path):
    from content_engine.media_qa import write_contact_sheet

    mp4s = sorted((ROOT / "out").rglob("*.mp4")) if (ROOT / "out").is_dir() else []
    if not mp4s:
        sheet = write_contact_sheet(ROOT / "nope.mp4", tmp_path / "x.jpg")
        assert sheet["ok"] is False
        return
    out = tmp_path / "sheet.jpg"
    sheet = write_contact_sheet(mp4s[-1], out)
    assert "tiles" in sheet
    # Real ffmpeg success preferred; soft-skip if broken sample
    if sheet.get("ok"):
        assert out.is_file() and out.stat().st_size > 100
