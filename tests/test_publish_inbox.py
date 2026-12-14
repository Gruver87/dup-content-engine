"""Publish inbox helper + status shape."""

from __future__ import annotations

import json
from pathlib import Path

from content_engine.publish_inbox import caption_for_pack, find_latest_allow
from content_engine.tiktok_status import STATUS_URL

ROOT = Path(__file__).resolve().parents[1]


def test_status_url_official():
    assert STATUS_URL.startswith("https://open.tiktokapis.com/")
    assert "status/fetch" in STATUS_URL


def test_find_latest_allow_or_honest_miss():
    found = find_latest_allow([ROOT / "out" / "quickstart", ROOT / "out" / "nope"])
    if found.get("ok"):
        assert Path(found["mp4"]).is_file()
        assert Path(found["pack_path"]).is_file()
    else:
        assert "error" in found


def test_caption_for_pack_from_allow(tmp_path: Path):
    pack = {
        "gate": {"allowed": True, "detail": "ALLOW"},
        "title": "Hello Inbox",
        "description": "desc",
        "tags": ["dup"],
        "scenes": [{"id": "s0", "text": "hi", "visual_query": "x"}],
    }
    p = tmp_path / "verified_pack_x.json"
    p.write_text(json.dumps(pack), encoding="utf-8")
    cap = caption_for_pack(p)
    assert "Hello Inbox" in cap
    assert caption_for_pack(p, caption="custom") == "custom"
