"""Local templates + publish next countdown."""

from __future__ import annotations

from content_engine.publish_preflight import publish_next
from content_engine.templates_local import list_templates


def test_list_templates_has_fixtures():
    report = list_templates()
    assert report["ok"] is True
    assert report["count"] >= 1
    assert "CapCut" in report["honesty"] or "not CapCut" in report["honesty"]
    ids = {i["id"] for i in report["items"]}
    assert "demo_script" in ids


def test_publish_next_shape():
    nxt = publish_next()
    assert nxt["schema"] == "dup.content_publish_next.v1"
    assert "live_allowed_now" in nxt
    assert "hours_remaining" in nxt
    assert "next_cmd" in nxt
