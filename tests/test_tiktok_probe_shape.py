"""TikTok probe module shape — network optional."""

from __future__ import annotations

from content_engine.tiktok_probe import CREATOR_INFO_URL, probe_tiktok


def test_creator_info_url_official():
    assert CREATOR_INFO_URL.startswith("https://open.tiktokapis.com/")
    assert "creator_info" in CREATOR_INFO_URL


def test_probe_returns_schema_without_leaking_token_key_name_as_value():
    # May succeed or fail depending on env; must never include raw access_token field
    result = probe_tiktok(refresh_on_fail=False)
    assert result.get("schema") == "dup.content_tiktok_probe.v1"
    assert "access_token" not in result
    assert "honesty" in result
