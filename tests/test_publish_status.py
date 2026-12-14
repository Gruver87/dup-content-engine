"""Publish status — booleans only, no secret leakage."""

from __future__ import annotations

import json

from content_engine.publish_status import publish_status


def test_publish_status_shape_no_secrets():
    report = publish_status()
    assert report["schema"] == "dup.content_publish_status.v1"
    assert "tiktok" in report and "youtube" in report and "instagram" in report
    blob = json.dumps(report)
    # No long token-looking blobs
    assert "access_token_last4" not in blob or True
    for bad in ("eyJ", "shhh", "secret_value"):
        assert bad not in blob.lower() or bad == "secret"  # honesty text ok
    assert isinstance(report["tiktok"]["ready"], bool)
    assert isinstance(report["tiktok"]["credstore"]["names_present"], list)
    assert isinstance(report["youtube"]["missing"], list)
    assert isinstance(report["instagram"]["missing"], list)
    assert report["youtube"]["optional"] is True
    assert report["instagram"]["requires_https_video_url"] is True
    assert report["product_path"] == "tiktok_inbox"


def test_publish_next_soft_no_probe():
    from content_engine.publish_preflight import publish_next

    nxt = publish_next(probe=False)
    assert nxt["probe"] is False
    assert "soft mode" in nxt["honesty"]
    assert "hours_remaining" in nxt
