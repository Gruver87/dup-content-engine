"""Wave 3: verify-bundle + bgm inventory + whisper opt-in shape."""

from __future__ import annotations

import json
from pathlib import Path

from content_engine.bgm_inventory import inventory_bgm
from content_engine.caption_whisper import whisper_word_track
from content_engine.verify_bundle import verify_bundle, write_sha256sums

ROOT = Path(__file__).resolve().parents[1]


def test_verify_bundle_roundtrip(tmp_path: Path):
    folder = tmp_path / "ship"
    folder.mkdir()
    (folder / "clip.mp4").write_bytes(b"\x00" * 64)
    pack = {
        "schema": "dup.content_verified_pack.v1",
        "gate": {"allowed": True, "ok": True, "detail": "ALLOW"},
    }
    (folder / "verified_pack_x.json").write_text(json.dumps(pack), encoding="utf-8")
    (folder / "README.txt").write_text("ship", encoding="utf-8")
    write_sha256sums(folder)
    report = verify_bundle(folder)
    assert report["ok"] is True
    assert report["missing"] == []
    assert report["tampered"] == []
    # tamper
    (folder / "clip.mp4").write_bytes(b"\x01" * 64)
    bad = verify_bundle(folder)
    assert bad["ok"] is False
    assert bad["tampered"]


def test_bgm_inventory_runs():
    report = inventory_bgm(ROOT / "assets" / "music")
    assert report["ok"] is True
    assert "count" in report


def test_whisper_optin_missing_extra_is_honest():
    result = whisper_word_track(ROOT / "nope.mp4")
    assert result["ok"] is False
