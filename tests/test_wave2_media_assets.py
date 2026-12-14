"""Wave 2: media QA + assets inventory."""

from __future__ import annotations

from pathlib import Path

from content_engine.assets_inventory import inventory_assets
from content_engine.media_qa import run_media_qa

ROOT = Path(__file__).resolve().parents[1]


def test_assets_inventory_runs():
    report = inventory_assets(ROOT / "assets")
    assert report["ok"] is True
    assert "count" in report
    assert report["schema"] == "dup.content_assets_inventory.v1"


def test_media_qa_on_quickstart_if_present():
    qs = ROOT / "out" / "quickstart"
    mp4s = sorted(qs.glob("*.mp4")) if qs.is_dir() else []
    if not mp4s:
        # Skip-shaped: still validate API on missing → empty findings
        report = run_media_qa(ROOT / "nope.mp4")
        assert report["schema"] == "dup.content_media_qa.v1"
        assert report["findings"] == []
        return
    report = run_media_qa(mp4s[-1])
    assert report["schema"] == "dup.content_media_qa.v1"
    assert "silence_ok" in report
    assert "black_ok" in report
    assert "not taste" in report["note"] or "structural" in report["note"]
