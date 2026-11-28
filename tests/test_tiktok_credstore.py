"""TikTok credentials: single shared Credential Manager store (fake in-memory store, no real Windows calls)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from content_engine import tiktok_credstore as cs
from content_engine.env_file import load_dotenv


@pytest.fixture()
def fake_store(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    store: dict[str, str] = {}
    monkeypatch.setattr(cs, "available", lambda: True)
    monkeypatch.setattr(cs, "get_secret", lambda name: store.get(name))

    def _set(name: str, value: str) -> None:
        if name not in cs.TIKTOK_KEY_NAMES:
            raise cs.CredStoreError(f"{name!r} not handled")
        if not value:
            raise cs.CredStoreError("empty")
        store[name] = value

    monkeypatch.setattr(cs, "set_secret", _set)
    # Keep os.environ clean: register every TikTok name so monkeypatch restores absence at teardown.
    for name in cs.TIKTOK_KEY_NAMES:
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    return store


def test_persist_tokens_writes_store_not_file(fake_store: dict[str, str], tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("OTHER_KEY=1\n", encoding="utf-8")
    where = cs.persist_tokens({"TIKTOK_ACCESS_TOKEN": "a1", "TIKTOK_REFRESH_TOKEN": "r1"}, env_path=env)
    assert where == ["credential_manager"]
    assert fake_store == {"TIKTOK_ACCESS_TOKEN": "a1", "TIKTOK_REFRESH_TOKEN": "r1"}
    assert env.read_text(encoding="utf-8") == "OTHER_KEY=1\n"  # no plaintext tokens written


def test_persist_tokens_refuses_non_tiktok_name(fake_store: dict[str, str], tmp_path: Path) -> None:
    with pytest.raises(cs.CredStoreError):
        cs.persist_tokens({"PEXELS_API_KEY": "x"}, env_path=tmp_path / ".env")
    assert fake_store == {}


def test_persist_tokens_falls_back_to_file_when_unavailable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(cs, "available", lambda: False)
    monkeypatch.setenv("TIKTOK_REFRESH_TOKEN", "")
    monkeypatch.delenv("TIKTOK_REFRESH_TOKEN")
    env = tmp_path / ".env"
    where = cs.persist_tokens({"TIKTOK_REFRESH_TOKEN": "r2"}, env_path=env)
    assert where == [str(env)]
    assert "TIKTOK_REFRESH_TOKEN=r2" in env.read_text(encoding="utf-8")


def test_load_dotenv_store_overrides_file(fake_store: dict[str, str], tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("TIKTOK_REFRESH_TOKEN=stale-from-file\n", encoding="utf-8")
    fake_store["TIKTOK_REFRESH_TOKEN"] = "current-in-store"
    load_dotenv(env)
    assert os.environ["TIKTOK_REFRESH_TOKEN"] == "current-in-store"


def test_load_dotenv_store_read_error_is_raised(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(cs, "available", lambda: True)

    def _boom(name: str) -> str | None:
        raise cs.CredStoreError("CredReadW failed (Windows error 5).")

    monkeypatch.setattr(cs, "get_secret", _boom)
    for name in cs.TIKTOK_KEY_NAMES:
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    with pytest.raises(cs.CredStoreError):
        load_dotenv(tmp_path / ".env")


def test_migrate_removes_lines_only_after_verified_write(fake_store: dict[str, str], tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "# header\nKEEP_ME=yes\nTIKTOK_ACCESS_TOKEN=a9\nTIKTOK_REFRESH_TOKEN=r9\nTIKTOK_PRIVACY_LEVEL=SELF_ONLY\n",
        encoding="utf-8",
    )
    result = cs.migrate_env_file(env, remove_file_lines=True)
    assert result["ok"] is True
    assert result["removed_lines"] == 3
    assert fake_store["TIKTOK_REFRESH_TOKEN"] == "r9"
    text = env.read_text(encoding="utf-8")
    assert "KEEP_ME=yes" in text
    assert "TIKTOK_" not in text


def test_migrate_mismatch_keeps_file_untouched(
    monkeypatch: pytest.MonkeyPatch, fake_store: dict[str, str], tmp_path: Path
) -> None:
    env = tmp_path / ".env"
    original = "TIKTOK_REFRESH_TOKEN=r7\n"
    env.write_text(original, encoding="utf-8")
    # Read-back returns a different value: the migration must not delete the only copy.
    monkeypatch.setattr(cs, "get_secret", lambda name: "something-else")
    result = cs.migrate_env_file(env, remove_file_lines=True)
    assert result["ok"] is False
    assert result["mismatched"] == ["TIKTOK_REFRESH_TOKEN"]
    assert env.read_text(encoding="utf-8") == original
