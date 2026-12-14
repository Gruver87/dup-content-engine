"""Publish evidence persistence — no secrets."""

from __future__ import annotations

import json
from pathlib import Path

from content_engine.publish_evidence import record_publish, read_last_publish


def test_record_and_read(tmp_path: Path, monkeypatch):
    import content_engine.publish_evidence as pe

    monkeypatch.setattr(pe, "EVIDENCE_DIR", tmp_path)
    monkeypatch.setattr(pe, "LAST_PATH", tmp_path / "last_publish.json")
    monkeypatch.setattr(pe, "LAST_DRY_PATH", tmp_path / "last_dry_run.json")
    monkeypatch.setattr(pe, "HISTORY_PATH", tmp_path / "publish_history.jsonl")
    monkeypatch.setattr(pe, "README_PATH", tmp_path / "README.txt")
    out = record_publish(
        {
            "ok": True,
            "dry_run": False,
            "platform": "tiktok",
            "mode": "inbox",
            "publish_id": "v_inbox_file~test",
            "access_token": "SHOULD_NOT_PERSIST",
            "mp4": "x.mp4",
        }
    )
    assert out["ok"] is True
    last = read_last_publish()
    assert last.get("publish_id") == "v_inbox_file~test"
    blob = json.dumps(last)
    assert "SHOULD_NOT_PERSIST" not in blob
    assert "access_token" not in last


def test_dry_run_does_not_clobber_live(tmp_path: Path, monkeypatch):
    import content_engine.publish_evidence as pe

    monkeypatch.setattr(pe, "EVIDENCE_DIR", tmp_path)
    monkeypatch.setattr(pe, "LAST_PATH", tmp_path / "last_publish.json")
    monkeypatch.setattr(pe, "LAST_DRY_PATH", tmp_path / "last_dry_run.json")
    monkeypatch.setattr(pe, "HISTORY_PATH", tmp_path / "publish_history.jsonl")
    monkeypatch.setattr(pe, "README_PATH", tmp_path / "README.txt")
    record_publish(
        {
            "ok": True,
            "dry_run": False,
            "publish_id": "v_inbox_file~live",
            "mode": "inbox",
            "platform": "tiktok",
        }
    )
    dry = record_publish(
        {
            "ok": True,
            "dry_run": True,
            "mode": "inbox",
            "platform": "tiktok",
            "message": "dry",
        }
    )
    assert dry.get("preserved_live") is True
    last = read_last_publish()
    assert last.get("publish_id") == "v_inbox_file~live"
    assert last.get("dry_run") is False
    assert (tmp_path / "last_dry_run.json").is_file()


def test_status_digest_includes_publish_last():
    from content_engine.status_digest import build_status

    st = build_status()
    assert st.get("ok") is True
    assert "publish" in st
    # last may be None if evidence missing; key must exist
    assert "last" in st["publish"]
