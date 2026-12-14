"""Publish preflight shape — uses real audit if present."""

from __future__ import annotations

from content_engine.publish_preflight import audit_publish_stats, publish_preflight


def test_audit_stats_shape():
    stats = audit_publish_stats()
    assert "posted_today" in stats
    assert isinstance(stats["posted_today"], int)


def test_preflight_schema_without_forcing_network_fail():
    # probe=False avoids network in unit path
    report = publish_preflight(live=False, probe=False)
    assert report["schema"] == "dup.content_publish_preflight.v1"
    names = {c["name"] for c in report["checks"]}
    assert "daily_cap" in names
    assert "min_gap" in names
    assert "limits" in report
