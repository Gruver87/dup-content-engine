"""Finish kit soft Media QA — does not invent growth; soft only."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

from content_engine.finish_kit import finish_allow_run
from content_engine.ops_api import action_looks


def test_action_looks_shape():
    report = action_looks()
    assert report["ok"] is True
    assert "warm" in report["presets"]
    assert "cinematic" in report["presets"]


def test_action_media_qa_missing_path():
    from content_engine.ops_api import action_media_qa

    r = action_media_qa({})
    assert r["ok"] is False
    assert "mp4" in str(r.get("error") or "").lower()


def test_ready_media_qa_soft_skipped_for_tiny_file(tmp_path: Path):
    from content_engine.ready_check import check_ready

    mp4 = tmp_path / "tiny.mp4"
    pack = tmp_path / "verified_pack_t.json"
    mp4.write_bytes(b"x" * 1000)
    pack.write_text(
        '{"gate":{"allowed":true,"detail":"ALLOW"},"title":"t"}',
        encoding="utf-8",
    )
    r = check_ready(mp4=mp4, pack_path=pack)
    # tiny file: hard size fail; media_qa_soft not run (<250k)
    assert r["media_qa_soft"] is None
    assert any(c["name"] == "mp4_size" and not c["ok"] for c in r["checks"])


def test_finish_includes_media_qa_soft(tmp_path: Path):
    mp4 = tmp_path / "clip.mp4"
    pack = tmp_path / "verified_pack_x.json"
    mp4.write_bytes(b"not-a-real-mp4")
    pack.write_text(
        '{"gate":{"allowed":true,"detail":"ALLOW"},"title":"t","output_mp4":""}',
        encoding="utf-8",
    )
    fake_qa = {
        "ok": True,
        "warnings": [],
        "silence_events": 0,
        "black_events": 0,
        "freeze_events": 0,
        "loudness": {"lufs_integrated": -14.0, "true_peak_dbtp": -2.0},
    }
    with (
        mock.patch("content_engine.finish_kit.build_bundle", return_value={"ok": True}),
        mock.patch(
            "content_engine.finish_kit.copy_from_paths",
            return_value={"ok": True, "title": "t", "caption": "c", "honesty": "h"},
        ),
        mock.patch(
            "content_engine.finish_kit.check_ready",
            return_value={"ready": True, "publish": {"youtube_ready": False, "instagram_ready": False}},
        ),
        mock.patch(
            "content_engine.publish_preflight.publish_next",
            return_value={
                "live_allowed_now": False,
                "hours_remaining": 1.0,
                "ready_at_utc": None,
                "next_cmd": "wait",
            },
        ),
        mock.patch("content_engine.media_qa.run_media_qa", return_value=fake_qa),
    ):
        # mp4.is_file() true but tiny — finish checks is_file only
        out = finish_allow_run(mp4, pack, ship_dir=tmp_path / "ship")
    assert "media_qa_soft" in out
    assert out["media_qa_soft"]["ok_soft"] is True
    assert out["media_qa_soft"]["silence_events"] == 0
    assert "Soft Media QA" in out["media_qa_soft"]["honesty"]
